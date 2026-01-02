"""
Bash Execution Tool for Google ADK
==================================

Provides bash command execution with security validation.
Uses the existing security module for command allowlisting.
"""

import re
import subprocess
from pathlib import Path
from typing import Optional

from google.adk.tools import FunctionTool

from autonomous_coding.process_tracker import ProcessTracker
from autonomous_coding.security import (
    ALLOWED_COMMANDS,
    COMMANDS_NEEDING_EXTRA_VALIDATION,
    extract_commands,
    get_command_for_validation,
    split_command_segments,
    validate_chmod_command,
    validate_init_script,
    validate_pkill_command,
)

from .base import truncate_output, validate_path

# Default timeout in seconds
DEFAULT_TIMEOUT_SECONDS = 120

# Maximum timeout in seconds
MAX_TIMEOUT_SECONDS = 600


def create_bash_tool(
    project_dir: Path,
    process_tracker: Optional[ProcessTracker] = None,
) -> FunctionTool:
    """
    Create a Bash execution tool bound to the given project directory.

    Args:
        project_dir: The project directory for workdir validation
        process_tracker: Optional tracker to record background process PIDs

    Returns:
        A FunctionTool instance for executing bash commands
    """

    def bash(
        command: str,
        timeout: int = DEFAULT_TIMEOUT_SECONDS * 1000,
        workdir: str = "",
    ) -> str:
        """
        Execute bash commands in the project directory.

        Commands are validated against a security allowlist before execution.
        Only development-related commands are permitted.

        Args:
            command: The bash command to execute
            timeout: Timeout in milliseconds (max 600000 = 10 minutes)
            workdir: Working directory for the command. Defaults to project root.

        Returns:
            Command output (stdout + stderr combined), or error message
        """
        if not command:
            return "Error: command is required"

        # Convert timeout from milliseconds to seconds
        timeout_seconds = min(timeout // 1000, MAX_TIMEOUT_SECONDS)
        if timeout_seconds < 1:
            timeout_seconds = DEFAULT_TIMEOUT_SECONDS

        # Validate command against security allowlist
        is_allowed, error_msg = _validate_command(command)
        if not is_allowed:
            return f"Error: Command blocked by security policy: {error_msg}"

        # Determine working directory
        if workdir:
            is_valid, error_msg, cwd = validate_path(workdir, project_dir)
            if not is_valid:
                return error_msg
            if not cwd.is_dir():
                return f"Error: Working directory is not a directory: {workdir}"
        else:
            cwd = project_dir

        # Execute the command synchronously (ADK calls tools from sync context)
        return _run_command_sync(command, cwd, timeout_seconds, process_tracker)

    return FunctionTool(bash)


def _validate_command(command: str) -> tuple[bool, str]:
    """
    Validate a bash command against the security allowlist.

    Uses the same validation logic as the Claude provider security hook.

    Args:
        command: The command string to validate

    Returns:
        Tuple of (is_allowed, error_message)
    """
    # Extract all commands from the command string
    commands = extract_commands(command)

    if not commands:
        return False, f"Could not parse command for security validation: {command}"

    # Split into segments for per-command validation
    segments = split_command_segments(command)

    # Check each command against the allowlist
    for cmd in commands:
        if cmd not in ALLOWED_COMMANDS:
            return False, f"Command '{cmd}' is not in the allowed commands list"

        # Additional validation for sensitive commands
        if cmd in COMMANDS_NEEDING_EXTRA_VALIDATION:
            # Find the specific segment containing this command
            cmd_segment = get_command_for_validation(cmd, segments)
            if not cmd_segment:
                cmd_segment = command  # Fallback to full command

            if cmd == "pkill":
                allowed, reason = validate_pkill_command(cmd_segment)
                if not allowed:
                    return False, reason
            elif cmd == "chmod":
                allowed, reason = validate_chmod_command(cmd_segment)
                if not allowed:
                    return False, reason
            elif cmd == "init.sh":
                allowed, reason = validate_init_script(cmd_segment)
                if not allowed:
                    return False, reason

    return True, ""


def _is_background_command(command: str) -> bool:
    """
    Check if a command runs in the background.

    Args:
        command: The command string

    Returns:
        True if the command ends with & (background operator)
    """
    # Strip whitespace and check for trailing &
    stripped = command.rstrip()
    return stripped.endswith("&") and not stripped.endswith("&&")


# Marker for PID extraction from wrapped commands
_PID_MARKER = "__SPAWNED_PID__:"


def _run_command_sync(
    command: str,
    cwd: Path,
    timeout_seconds: int,
    process_tracker: Optional[ProcessTracker] = None,
) -> str:
    """
    Execute a bash command synchronously.

    Uses subprocess.run for synchronous execution, which is required
    because Google ADK FunctionTool calls are made from within an
    already-running async event loop.

    For background commands (ending with &), wraps the command to capture
    the PID and registers it with the process tracker.

    Args:
        command: The command to execute
        cwd: Working directory
        timeout_seconds: Timeout in seconds
        process_tracker: Optional tracker to record background process PIDs

    Returns:
        Combined stdout and stderr output, or error message
    """
    is_background = _is_background_command(command)

    # Wrap background commands to capture PID
    if is_background and process_tracker is not None:
        # Remove trailing & and whitespace
        base_command = command.rstrip().rstrip("&").rstrip()
        # Wrap in subshell and capture PID
        wrapped_command = f"({base_command}) & echo '{_PID_MARKER}'$!"
    else:
        wrapped_command = command

    try:
        result = subprocess.run(
            wrapped_command,
            shell=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            cwd=str(cwd),
            timeout=timeout_seconds,
            text=True,
        )

        output = result.stdout or ""

        # Extract and register PID from background commands
        if is_background and process_tracker is not None:
            pid_match = re.search(rf"{_PID_MARKER}(\d+)", output)
            if pid_match:
                pid = int(pid_match.group(1))
                process_tracker.register(pid)
                # Clean up the PID marker from output
                output = re.sub(rf"{_PID_MARKER}\d+\n?", "", output)

        # Add return code info if non-zero
        if result.returncode != 0:
            output = f"{output}\n[Exit code: {result.returncode}]"

        return truncate_output(output)

    except subprocess.TimeoutExpired:
        return f"Error: Command timed out after {timeout_seconds} seconds"
    except Exception as e:
        return f"Error: Failed to execute command: {e}"
