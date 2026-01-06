"""
Agent Session Logic
===================

Core agent interaction functions for running autonomous coding sessions.
"""

import asyncio
import re
from pathlib import Path
from typing import Optional

from autonomous_coding.cleanup import perform_cleanup
from autonomous_coding.mcp import load_mcp_config, merge_mcp_configs
from autonomous_coding.output import (
    BaseRenderer,
    get_renderer,
    normalize_event,
)
from autonomous_coding.progress import print_progress_summary
from autonomous_coding.prompts import (
    copy_features_spec_to_project,
    copy_spec_to_project,
    get_coding_prompt,
    get_initializer_prompt,
)
from autonomous_coding.providers import get_default_provider_name, get_provider
from autonomous_coding.providers.base import BaseProvider

# Configuration
AUTO_CONTINUE_DELAY_SECONDS = 3

# Rate limit handling with exponential backoff
DEFAULT_RATE_LIMIT_WAIT_SECONDS = 60
MAX_RATE_LIMIT_WAIT_SECONDS = 600  # 10 minutes max
RATE_LIMIT_BACKOFF_FACTOR = (
    1.5  # Multiply wait time by this factor for each consecutive 429
)
RATE_LIMIT_BACKOFF_BASE_BUFFER = 5  # Base buffer added to suggested delay

COMPLETION_SIGNAL = "===== DEVELOPMENT COMPLETE ====="
BLOCKED_SIGNAL = "===== DEVELOPMENT BLOCKED ====="


def cleanup_tracked_processes(provider: BaseProvider) -> None:
    """
    Kill only processes that were spawned during this agent session.

    Uses the provider's process tracker to identify processes started
    by the agent, ensuring we don't kill unrelated user processes.

    Args:
        provider: The LLM provider instance with process tracker
    """
    tracker = provider.process_tracker

    if tracker.is_empty():
        print("  No background processes to clean up")
        return

    results = tracker.cleanup_all()

    killed = [pid for pid, result in results.items() if result == "killed"]
    already_dead = [pid for pid, result in results.items() if result == "already_dead"]

    if killed:
        print(f"  Stopped {len(killed)} background process(es)")
        for pid in killed:
            print(f"    PID {pid}: terminated")

    if already_dead:
        print(f"  {len(already_dead)} process(es) already exited")


class RateLimitTracker:
    """Tracks consecutive rate limit errors for exponential backoff."""

    def __init__(self):
        self.consecutive_rate_limits = 0

    def record_rate_limit(self) -> int:
        """Record a rate limit error and return the current count."""
        self.consecutive_rate_limits += 1
        return self.consecutive_rate_limits

    def reset(self) -> None:
        """Reset the counter after a successful request."""
        self.consecutive_rate_limits = 0

    def get_backoff_multiplier(self) -> float:
        """Get the current backoff multiplier based on consecutive failures."""
        if self.consecutive_rate_limits <= 1:
            return 1.0
        # Exponential backoff: 1.5^(n-1) where n is consecutive failures
        return RATE_LIMIT_BACKOFF_FACTOR ** (self.consecutive_rate_limits - 1)


def calculate_rate_limit_delay(
    error_message: str,
    rate_limit_tracker: RateLimitTracker,
) -> float:
    """
    Calculate the delay for a rate limit with exponential backoff.

    Args:
        error_message: The error message (may contain suggested retry delay)
        rate_limit_tracker: Tracker for consecutive rate limit errors

    Returns:
        Delay in seconds to wait before retrying
    """
    # Record this rate limit
    consecutive_count = rate_limit_tracker.record_rate_limit()

    # Try to parse the suggested delay from the error message
    base_delay = _parse_rate_limit_delay(error_message)
    if base_delay is None:
        base_delay = DEFAULT_RATE_LIMIT_WAIT_SECONDS

    # Apply exponential backoff multiplier
    multiplier = rate_limit_tracker.get_backoff_multiplier()
    buffer = RATE_LIMIT_BACKOFF_BASE_BUFFER * multiplier

    # Calculate total delay
    delay = (base_delay + buffer) * multiplier

    # Cap at maximum
    delay = min(delay, MAX_RATE_LIMIT_WAIT_SECONDS)

    if consecutive_count > 1:
        print(
            f"   (Consecutive rate limit #{consecutive_count}, backoff multiplier: {multiplier:.1f}x)"
        )

    return delay


def _parse_rate_limit_delay(error_message: str) -> Optional[float]:
    """
    Parse retry delay from rate limit error messages.

    Handles formats like:
    - "Please retry in 37.550000809s."
    - "'retryDelay': '37s'"

    Args:
        error_message: The error message string

    Returns:
        Delay in seconds, or None if not parseable
    """
    # Try to find "retry in Xs" or "retry in X.Xs" pattern
    patterns = [
        r"retry in (\d+\.?\d*)s",  # "retry in 37.55s"
        r"retryDelay['\"]:\s*['\"](\d+)s['\"]",  # "'retryDelay': '37s'"
        r"(\d+\.?\d*)\s*seconds?",  # "37 seconds"
    ]

    for pattern in patterns:
        match = re.search(pattern, error_message, re.IGNORECASE)
        if match:
            try:
                return float(match.group(1))
            except ValueError:
                continue

    return None


def _is_rate_limit_error(error_message: str) -> bool:
    """Check if an error is a rate limit (429) error."""
    rate_limit_indicators = [
        "429",
        "RESOURCE_EXHAUSTED",
        "rate limit",
        "quota exceeded",
        "too many requests",
    ]
    error_lower = error_message.lower()
    return any(indicator.lower() in error_lower for indicator in rate_limit_indicators)


async def run_agent_session(
    provider: BaseProvider,
    message: str,
    project_dir: Path,
    rate_limit_tracker: Optional[RateLimitTracker] = None,
    renderer: Optional[BaseRenderer] = None,
) -> tuple[str, str]:
    """
    Run a single agent session using a provider.

    Args:
        provider: The LLM provider instance
        message: The prompt to send
        project_dir: Project directory path
        rate_limit_tracker: Optional tracker for rate limit backoff
        renderer: Optional output renderer (default: PlainTextRenderer)

    Returns:
        (status, response_text) where status is:
        - "continue" if agent should continue working
        - "complete" if all features are done
        - "rate_limited" if hit rate limit (will auto-retry)
        - "error" if an error occurred
    """
    # Use default renderer if not provided
    if renderer is None:
        renderer = get_renderer()

    print(f"Sending prompt to {provider.name} provider...\n")

    try:
        # Collect response text via renderer
        async for event in provider.run(message):
            # Normalize provider event to OutputEvent(s)
            output_events = normalize_event(event, provider.name)

            # Render each normalized event
            for output_event in output_events:
                renderer.render(output_event)

        # Get accumulated text from renderer
        response_text = renderer.get_accumulated_text()
        renderer.end_session()

        # Check for completion or blocked signals
        if COMPLETION_SIGNAL in response_text:
            return "complete", response_text
        if BLOCKED_SIGNAL in response_text:
            return "blocked", response_text

        return "continue", response_text

    except Exception as e:
        error_str = str(e)
        print(f"Error during agent session: {e}")

        # Check for rate limit errors and handle with exponential backoff
        if _is_rate_limit_error(error_str):
            if rate_limit_tracker is None:
                rate_limit_tracker = RateLimitTracker()

            delay = calculate_rate_limit_delay(error_str, rate_limit_tracker)

            print(f"\n[Rate Limited] Waiting {delay:.0f} seconds before retry...")
            await asyncio.sleep(delay)
            return "rate_limited", error_str

        return "error", error_str


async def run_autonomous_agent(
    project_dir: Path,
    spec_path: Optional[Path] = None,
    model: Optional[str] = None,
    max_iterations: Optional[int] = None,
    mode: str = "greenfield",
    features_spec_path: Optional[Path] = None,
    mcp_config_path: Optional[Path] = None,
    provider_name: Optional[str] = None,
    renderer: Optional[BaseRenderer] = None,
    cleanup: bool = True,
    debug_log: bool = False,
) -> None:
    """
    Run the autonomous agent loop.

    Args:
        project_dir: Directory for the project
        spec_path: Path to the application specification file (optional in extend mode with features_spec)
        model: Model to use (default: provider's default model)
        max_iterations: Maximum number of iterations (None for unlimited)
        mode: "greenfield" (build new app) or "extend" (add to existing project)
        features_spec_path: Optional path to features specification (extend mode only)
        mcp_config_path: Optional path to MCP configuration JSON file
        provider_name: LLM provider to use (default: from env or 'claude')
        renderer: Output renderer (default: PlainTextRenderer)
        cleanup: Whether to run cleanup after completion (default: True)
        debug_log: Whether to save agent output log (default: False)
    """
    # Use default renderer if not provided
    if renderer is None:
        renderer = get_renderer()
    # Get provider
    provider_name = provider_name or get_default_provider_name()
    provider_class = get_provider(provider_name)

    # Create provider instance
    provider = provider_class(mode=mode)

    # Use provider's default model if not specified
    model = model or provider.default_model

    mode_display = "GREENFIELD" if mode == "greenfield" else "EXTENSION"
    print("\n" + "=" * 70)
    print(f"  AUTONOMOUS CODING AGENT - {mode_display} MODE")
    print("=" * 70)
    print(f"\nProject directory: {project_dir}")
    if spec_path:
        print(f"Specification: {spec_path}")
    if features_spec_path:
        print(f"Features spec: {features_spec_path}")
    if mcp_config_path:
        print(f"MCP config: {mcp_config_path}")
    print(f"Provider: {provider_name}")
    print(f"Model: {model}")
    print(f"Mode: {mode}")
    if max_iterations:
        print(f"Max iterations: {max_iterations}")
    else:
        print("Max iterations: Unlimited (will run until completion)")
    print()

    # Create project directory (for greenfield) or verify it exists (for extend)
    if mode == "extend":
        if not project_dir.exists():
            raise ValueError(f"Project directory does not exist: {project_dir}")
    else:
        project_dir.mkdir(parents=True, exist_ok=True)

    # Check if this is a fresh start or continuation
    tests_file = project_dir / "feature_list.json"
    is_first_run = not tests_file.exists()

    if is_first_run:
        if mode == "extend":
            print("Fresh extension - will analyze existing codebase first")
            print()
            print("=" * 70)
            print("  NOTE: First session analyzes your codebase and creates tasks.")
            print("  This may take 5-15 minutes. Watch for [Tool: ...] output.")
            print("=" * 70)
        else:
            print("Fresh start - will use initializer agent")
            print()
            print("=" * 70)
            print("  NOTE: First session takes 10-20+ minutes!")
            print("  The agent is generating 200 detailed test cases.")
            print(
                "  This may appear to hang - it's working. Watch for [Tool: ...] output."
            )
            print("=" * 70)
        print()
        # Copy the user's app spec into the project directory for the agent to read
        if spec_path:
            copy_spec_to_project(project_dir, spec_path)
        # Copy features spec if provided (extend mode only)
        if features_spec_path:
            copy_features_spec_to_project(project_dir, features_spec_path)
    else:
        print("Continuing existing work")
        print_progress_summary(project_dir)

    # Load MCP configuration
    mcp_config = None
    if mcp_config_path:
        additional_config = load_mcp_config(mcp_config_path)
        servers, tools = merge_mcp_configs(additional_config)
        mcp_config = {"servers": servers, "allowed_tools": tools}

    # Main loop
    iteration = 0
    rate_limit_tracker = RateLimitTracker()
    final_status = "unknown"

    try:
        while True:
            iteration += 1

            # Check max iterations
            if max_iterations and iteration > max_iterations:
                print(f"\nReached max iterations ({max_iterations})")
                print("To continue, run the script again without --max-iterations")
                break

            # Create fresh provider session for each iteration
            await provider.create_session(
                project_dir=project_dir,
                model=model,
                mcp_config=mcp_config,
            )

            # Reset renderer for new session (before is_first_run changes)
            renderer.reset()

            # Format session counter for display
            if max_iterations:
                session_label = f"Session {iteration}/{max_iterations}"
            else:
                session_label = f"Session {iteration}/∞"

            renderer.start_session(
                iteration,
                f"{session_label}: {'INITIALIZER' if is_first_run else 'CODING AGENT'}",
            )

            # Choose prompt based on session type and mode
            if is_first_run:
                # Wrap feature generation in progress indicator
                with renderer.progress("Generating features..."):
                    prompt = get_initializer_prompt(mode)
                is_first_run = False  # Only use initializer once
            else:
                prompt = get_coding_prompt(mode)

            # Run session with async context manager
            async with provider:
                status, response = await run_agent_session(
                    provider, prompt, project_dir, rate_limit_tracker, renderer
                )

            # Handle status
            if status == "complete":
                rate_limit_tracker.reset()  # Reset on success
                final_status = "complete"
                print("\n" + "=" * 70)
                print("  ALL FEATURES COMPLETE!")
                print("=" * 70)
                print_progress_summary(project_dir)
                break

            elif status == "blocked":
                rate_limit_tracker.reset()  # Reset on success
                final_status = "blocked"
                print("\n" + "=" * 70)
                print("  DEVELOPMENT BLOCKED - Manual intervention required")
                print("=" * 70)
                print(
                    "\nSome tests require external action (e.g., database migrations,"
                )
                print(
                    "external services, or permission grants). See claude-progress.txt"
                )
                print("for details on what needs to be done manually.")
                print_progress_summary(project_dir)
                break

            elif status == "continue":
                rate_limit_tracker.reset()  # Reset on success
                print(
                    f"\nAgent will auto-continue in {AUTO_CONTINUE_DELAY_SECONDS}s..."
                )
                print_progress_summary(project_dir)
                await asyncio.sleep(AUTO_CONTINUE_DELAY_SECONDS)

            elif status == "rate_limited":
                # Rate limit already handled with appropriate delay in run_agent_session
                # Don't reset tracker - keep counting consecutive rate limits
                print("Resuming after rate limit...")
                # Don't increment iteration for rate limits - retry the same work
                iteration -= 1

            elif status == "error":
                rate_limit_tracker.reset()  # Reset on non-rate-limit error
                print("\nSession encountered an error")
                print("Will retry with a fresh session...")
                await asyncio.sleep(AUTO_CONTINUE_DELAY_SECONDS)

            # Small delay between sessions
            if max_iterations is None or iteration < max_iterations:
                print("\nPreparing next session...\n")
                await asyncio.sleep(1)

    finally:
        # Cleanup: Kill only processes that were spawned during this session
        # This runs whether the loop completes normally or is interrupted (Ctrl+C)
        print("\nCleaning up background processes...")
        cleanup_tracked_processes(provider)

    # Final summary
    print("\n" + "=" * 70)
    print("  SESSION COMPLETE")
    print("=" * 70)
    print(f"\nProject directory: {project_dir}")
    print_progress_summary(project_dir)

    # Print instructions for running the generated application
    print("\n" + "-" * 70)
    print("  TO RUN THE GENERATED APPLICATION:")
    print("-" * 70)
    print(f"\n  cd {project_dir.resolve()}")
    print("  ./init.sh           # Run the setup script")
    print("  # Or manually:")
    print("  npm install && npm run dev")
    print("\n  Then open http://localhost:3000 (or check init.sh for the URL)")
    print("-" * 70)

    print("\nDone!")

    # Run cleanup if enabled and we have a completion status
    if cleanup and final_status in ("complete", "blocked"):
        log_content = renderer.get_accumulated_text() if debug_log else None
        perform_cleanup(
            project_dir=project_dir,
            debug_log=debug_log,
            log_content=log_content,
            sessions=iteration,
            mode=mode,
            provider=provider_name or "claude",
            model=model or "unknown",
            status=final_status,
        )
