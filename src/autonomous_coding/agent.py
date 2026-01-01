"""
Agent Session Logic
===================

Core agent interaction functions for running autonomous coding sessions.
"""

import asyncio
import re
import subprocess
from pathlib import Path
from typing import Any, Optional

from autonomous_coding.mcp import load_mcp_config, merge_mcp_configs
from autonomous_coding.progress import print_session_header, print_progress_summary
from autonomous_coding.providers import get_default_provider_name, get_provider
from autonomous_coding.providers.base import BaseProvider
from autonomous_coding.prompts import (
    get_initializer_prompt,
    get_coding_prompt,
    copy_spec_to_project,
    copy_features_spec_to_project,
)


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


def cleanup_dev_servers(project_dir: Path) -> None:
    """
    Kill any dev servers that may still be running.

    Looks for common dev server processes (node, npm, vite, next) and kills them.
    This ensures that backgrounded dev servers started during development are cleaned up.

    Args:
        project_dir: The project directory (used for logging)
    """
    dev_processes = ["node", "npm", "vite", "next"]
    killed_any = False

    for process_name in dev_processes:
        try:
            # Use pkill to kill processes by name
            # -f matches the full command line
            result = subprocess.run(
                ["pkill", "-f", process_name],
                capture_output=True,
                text=True,
                timeout=5,
            )
            # pkill returns 0 if it killed something, 1 if nothing matched
            if result.returncode == 0:
                killed_any = True
                print(f"  Stopped {process_name} processes")
        except (subprocess.TimeoutExpired, FileNotFoundError, OSError):
            # pkill might not exist on all systems, or might timeout
            # Just continue with the next process
            pass

    if killed_any:
        print()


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
) -> tuple[str, str]:
    """
    Run a single agent session using a provider.

    Args:
        provider: The LLM provider instance
        message: The prompt to send
        project_dir: Project directory path
        rate_limit_tracker: Optional tracker for rate limit backoff

    Returns:
        (status, response_text) where status is:
        - "continue" if agent should continue working
        - "complete" if all features are done
        - "rate_limited" if hit rate limit (will auto-retry)
        - "error" if an error occurred
    """
    print(f"Sending prompt to {provider.name} provider...\n")

    try:
        # Collect response text and show tool use
        response_text = ""
        async for event in provider.run(message):
            response_text += _process_provider_event(event, provider.name)

        print("\n" + "-" * 70 + "\n")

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


def _process_provider_event(event: Any, provider_name: str) -> str:
    """
    Process a provider event and extract text content.

    Handles different event formats from different providers.

    Args:
        event: The event from the provider
        provider_name: Name of the provider for format detection

    Returns:
        Any text content from the event
    """
    response_text = ""
    event_type = type(event).__name__

    if provider_name == "claude":
        # Claude SDK events
        if event_type == "AssistantMessage" and hasattr(event, "content"):
            for block in event.content:
                block_type = type(block).__name__

                if block_type == "TextBlock" and hasattr(block, "text"):
                    response_text += block.text
                    print(block.text, end="", flush=True)
                elif block_type == "ToolUseBlock" and hasattr(block, "name"):
                    print(f"\n[Tool: {block.name}]", flush=True)
                    if hasattr(block, "input"):
                        input_str = str(block.input)
                        if len(input_str) > 200:
                            print(f"   Input: {input_str[:200]}...", flush=True)
                        else:
                            print(f"   Input: {input_str}", flush=True)

        elif event_type == "UserMessage" and hasattr(event, "content"):
            for block in event.content:
                block_type = type(block).__name__

                if block_type == "ToolResultBlock":
                    result_content = getattr(block, "content", "")
                    is_error = getattr(block, "is_error", False)

                    if "blocked" in str(result_content).lower():
                        print(f"   [BLOCKED] {result_content}", flush=True)
                    elif is_error:
                        error_str = str(result_content)[:500]
                        print(f"   [Error] {error_str}", flush=True)
                    else:
                        print("   [Done]", flush=True)

    elif provider_name == "google":
        # Google ADK Event structure:
        # - event.content: Content with parts list
        # - event.content.parts[]: Part objects with text, function_call, or function_response
        # - event.author: "user" or "model"
        # - event.turn_complete: bool indicating end of turn

        if hasattr(event, "content") and event.content is not None:
            content = event.content
            parts = getattr(content, "parts", None) or []

            for part in parts:
                # Handle text content
                if hasattr(part, "text") and part.text:
                    response_text += part.text
                    print(part.text, end="", flush=True)

                # Handle function calls (tool invocations)
                if hasattr(part, "function_call") and part.function_call:
                    func_call = part.function_call
                    func_name = getattr(func_call, "name", "unknown")
                    func_args = getattr(func_call, "args", {})
                    print(f"\n[Tool: {func_name}]", flush=True)
                    if func_args:
                        args_str = str(func_args)
                        if len(args_str) > 200:
                            print(f"   Input: {args_str[:200]}...", flush=True)
                        else:
                            print(f"   Input: {args_str}", flush=True)

                # Handle function responses (tool results)
                if hasattr(part, "function_response") and part.function_response:
                    func_response = part.function_response
                    func_name = getattr(func_response, "name", "unknown")
                    response_content = getattr(func_response, "response", {})
                    # Check for errors or blocked status
                    response_str = str(response_content)
                    if (
                        "error" in response_str.lower()
                        or "blocked" in response_str.lower()
                    ):
                        print(
                            f"   [{func_name}] Error: {response_str[:200]}", flush=True
                        )
                    else:
                        print(f"   [{func_name}] Done", flush=True)

        # Show turn completion indicator
        if hasattr(event, "turn_complete") and event.turn_complete:
            print("\n[Turn complete]", flush=True)

    return response_text


async def run_autonomous_agent(
    project_dir: Path,
    spec_path: Optional[Path] = None,
    model: Optional[str] = None,
    max_iterations: Optional[int] = None,
    mode: str = "greenfield",
    features_spec_path: Optional[Path] = None,
    mcp_config_path: Optional[Path] = None,
    provider_name: Optional[str] = None,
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
    """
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

    try:
        while True:
            iteration += 1

            # Check max iterations
            if max_iterations and iteration > max_iterations:
                print(f"\nReached max iterations ({max_iterations})")
                print("To continue, run the script again without --max-iterations")
                break

            # Print session header
            print_session_header(iteration, is_first_run)

            # Create fresh provider session for each iteration
            await provider.create_session(
                project_dir=project_dir,
                model=model,
                mcp_config=mcp_config,
            )

            # Choose prompt based on session type and mode
            if is_first_run:
                prompt = get_initializer_prompt(mode)
                is_first_run = False  # Only use initializer once
            else:
                prompt = get_coding_prompt(mode)

            # Run session with async context manager
            async with provider:
                status, response = await run_agent_session(
                    provider, prompt, project_dir, rate_limit_tracker
                )

            # Handle status
            if status == "complete":
                rate_limit_tracker.reset()  # Reset on success
                print("\n" + "=" * 70)
                print("  ALL FEATURES COMPLETE!")
                print("=" * 70)
                print_progress_summary(project_dir)
                break

            elif status == "blocked":
                rate_limit_tracker.reset()  # Reset on success
                print("\n" + "=" * 70)
                print("  DEVELOPMENT BLOCKED - Manual intervention required")
                print("=" * 70)
                print("\nSome tests require external action (e.g., database migrations,")
                print("external services, or permission grants). See claude-progress.txt")
                print("for details on what needs to be done manually.")
                print_progress_summary(project_dir)
                break

            elif status == "continue":
                rate_limit_tracker.reset()  # Reset on success
                print(f"\nAgent will auto-continue in {AUTO_CONTINUE_DELAY_SECONDS}s...")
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
        # Cleanup: Kill any dev servers that were started during development
        # This runs whether the loop completes normally or is interrupted (Ctrl+C)
        print("\nCleaning up dev servers...")
        cleanup_dev_servers(project_dir)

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
