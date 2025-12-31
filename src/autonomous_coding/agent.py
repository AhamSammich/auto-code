"""
Agent Session Logic
===================

Core agent interaction functions for running autonomous coding sessions.
"""

import asyncio
from pathlib import Path
from typing import Optional

from claude_agent_sdk import ClaudeSDKClient

from autonomous_coding.client import create_client
from autonomous_coding.progress import print_session_header, print_progress_summary
from autonomous_coding.prompts import (
    get_initializer_prompt,
    get_coding_prompt,
    copy_spec_to_project,
    copy_features_spec_to_project,
)


# Configuration
AUTO_CONTINUE_DELAY_SECONDS = 3


COMPLETION_SIGNAL = "===== DEVELOPMENT COMPLETE ====="
BLOCKED_SIGNAL = "===== DEVELOPMENT BLOCKED ====="


async def run_agent_session(
    client: ClaudeSDKClient,
    message: str,
    project_dir: Path,
) -> tuple[str, str]:
    """
    Run a single agent session using Claude Agent SDK.

    Args:
        client: Claude SDK client
        message: The prompt to send
        project_dir: Project directory path

    Returns:
        (status, response_text) where status is:
        - "continue" if agent should continue working
        - "complete" if all features are done
        - "error" if an error occurred
    """
    print("Sending prompt to Claude Agent SDK...\n")

    try:
        # Send the query
        await client.query(message)

        # Collect response text and show tool use
        response_text = ""
        async for msg in client.receive_response():
            msg_type = type(msg).__name__

            # Handle AssistantMessage (text and tool use)
            if msg_type == "AssistantMessage" and hasattr(msg, "content"):
                for block in msg.content:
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

            # Handle UserMessage (tool results)
            elif msg_type == "UserMessage" and hasattr(msg, "content"):
                for block in msg.content:
                    block_type = type(block).__name__

                    if block_type == "ToolResultBlock":
                        result_content = getattr(block, "content", "")
                        is_error = getattr(block, "is_error", False)

                        # Check if command was blocked by security hook
                        if "blocked" in str(result_content).lower():
                            print(f"   [BLOCKED] {result_content}", flush=True)
                        elif is_error:
                            # Show errors (truncated)
                            error_str = str(result_content)[:500]
                            print(f"   [Error] {error_str}", flush=True)
                        else:
                            # Tool succeeded - just show brief confirmation
                            print("   [Done]", flush=True)

        print("\n" + "-" * 70 + "\n")

        # Check for completion or blocked signals
        if COMPLETION_SIGNAL in response_text:
            return "complete", response_text
        if BLOCKED_SIGNAL in response_text:
            return "blocked", response_text

        return "continue", response_text

    except Exception as e:
        print(f"Error during agent session: {e}")
        return "error", str(e)


async def run_autonomous_agent(
    project_dir: Path,
    spec_path: Optional[Path] = None,
    model: str = "claude-sonnet-4-5-20250929",
    max_iterations: Optional[int] = None,
    mode: str = "greenfield",
    features_spec_path: Optional[Path] = None,
    mcp_config_path: Optional[Path] = None,
) -> None:
    """
    Run the autonomous agent loop.

    Args:
        project_dir: Directory for the project
        spec_path: Path to the application specification file (optional in extend mode with features_spec)
        model: Claude model to use (default: claude-sonnet-4-5-20250929)
        max_iterations: Maximum number of iterations (None for unlimited)
        mode: "greenfield" (build new app) or "extend" (add to existing project)
        features_spec_path: Optional path to features specification (extend mode only)
        mcp_config_path: Optional path to MCP configuration JSON file
    """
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
            print("  This may appear to hang - it's working. Watch for [Tool: ...] output.")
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

    # Main loop
    iteration = 0

    while True:
        iteration += 1

        # Check max iterations
        if max_iterations and iteration > max_iterations:
            print(f"\nReached max iterations ({max_iterations})")
            print("To continue, run the script again without --max-iterations")
            break

        # Print session header
        print_session_header(iteration, is_first_run)

        # Create client (fresh context) with mode-specific settings
        client = create_client(project_dir, model, mode, mcp_config_path)

        # Choose prompt based on session type and mode
        if is_first_run:
            prompt = get_initializer_prompt(mode)
            is_first_run = False  # Only use initializer once
        else:
            prompt = get_coding_prompt(mode)

        # Run session with async context manager
        async with client:
            status, response = await run_agent_session(client, prompt, project_dir)

        # Handle status
        if status == "complete":
            print("\n" + "=" * 70)
            print("  ALL FEATURES COMPLETE!")
            print("=" * 70)
            print_progress_summary(project_dir)
            break

        elif status == "blocked":
            print("\n" + "=" * 70)
            print("  DEVELOPMENT BLOCKED - Manual intervention required")
            print("=" * 70)
            print("\nSome tests require external action (e.g., database migrations,")
            print("external services, or permission grants). See claude-progress.txt")
            print("for details on what needs to be done manually.")
            print_progress_summary(project_dir)
            break

        elif status == "continue":
            print(f"\nAgent will auto-continue in {AUTO_CONTINUE_DELAY_SECONDS}s...")
            print_progress_summary(project_dir)
            await asyncio.sleep(AUTO_CONTINUE_DELAY_SECONDS)

        elif status == "error":
            print("\nSession encountered an error")
            print("Will retry with a fresh session...")
            await asyncio.sleep(AUTO_CONTINUE_DELAY_SECONDS)

        # Small delay between sessions
        if max_iterations is None or iteration < max_iterations:
            print("\nPreparing next session...\n")
            await asyncio.sleep(1)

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
