"""
Claude Provider
================

Provider implementation for Claude Agent SDK.
Wraps the existing client.py functionality in the BaseProvider interface.
"""

import json
import os
from pathlib import Path
from typing import Any, AsyncIterator, Optional

from autonomous_coding.providers.base import BaseProvider


# Default model for Claude provider
DEFAULT_CLAUDE_MODEL = "claude-sonnet-4-5-20250929"

# Built-in tools available in Claude Agent SDK
BUILTIN_TOOLS = [
    "Read",
    "Write",
    "Edit",
    "Glob",
    "Grep",
    "Bash",
]


class ClaudeProvider(BaseProvider):
    """
    Claude Agent SDK provider implementation.

    Uses the Claude Agent SDK to run agent sessions with tool use,
    MCP servers, and security hooks.
    """

    def __init__(self, mode: str = "greenfield") -> None:
        """
        Initialize Claude provider.

        Args:
            mode: Operating mode - "greenfield" (new project) or "extend" (existing project)
        """
        self._mode = mode
        self._client: Any = None
        self._project_dir: Optional[Path] = None
        self._settings_file: Optional[Path] = None

    @property
    def name(self) -> str:
        """Provider name identifier."""
        return "claude"

    @property
    def default_model(self) -> str:
        """Default model for Claude provider."""
        return DEFAULT_CLAUDE_MODEL

    @property
    def supported_features(self) -> set[str]:
        """Set of features supported by Claude provider."""
        return {
            "mcp",
            "tool_use",
            "streaming",
            "thinking",
            "security_hooks",
        }

    def validate_auth(self) -> bool:
        """
        Check if Claude authentication credentials are available.

        Returns:
            True if credentials are available

        Raises:
            ValueError: If no credentials are found
        """
        if os.environ.get("ANTHROPIC_API_KEY") or os.environ.get(
            "CLAUDE_CODE_OAUTH_TOKEN"
        ):
            return True
        raise ValueError(
            "No authentication found. Set either:\n"
            "  - ANTHROPIC_API_KEY (API key from console.anthropic.com)\n"
            "  - CLAUDE_CODE_OAUTH_TOKEN (run 'claude setup-token')"
        )

    async def create_session(
        self,
        project_dir: Path,
        model: Optional[str] = None,
        system_prompt: Optional[str] = None,
        mcp_config: Optional[dict[str, Any]] = None,
    ) -> None:
        """
        Initialize a Claude agent session.

        Creates a ClaudeSDKClient with security settings, MCP servers,
        and the bash security hook.

        Args:
            project_dir: Project directory path for file operations
            model: Model identifier (uses default_model if None)
            system_prompt: System prompt for the agent (uses mode default if None)
            mcp_config: MCP configuration dict with 'servers' and 'allowed_tools'
        """
        # Import here to avoid import errors if SDK not installed
        from claude_agent_sdk import ClaudeAgentOptions, ClaudeSDKClient
        from claude_agent_sdk.types import HookMatcher

        from autonomous_coding.mcp import get_default_mcp_config
        from autonomous_coding.security import bash_security_hook

        # Validate authentication
        self.validate_auth()

        self._project_dir = project_dir
        use_model = model or self.default_model

        # Get MCP configuration
        if mcp_config:
            mcp_servers = mcp_config.get("servers", {})
            mcp_tools = mcp_config.get("allowed_tools", [])
            # Merge with defaults
            default_servers, default_tools = get_default_mcp_config()
            mcp_servers = {**default_servers, **mcp_servers}
            mcp_tools = list(set(default_tools + mcp_tools))
        else:
            mcp_servers, mcp_tools = get_default_mcp_config()

        # Create security settings based on mode
        security_settings = self._create_security_settings(mcp_tools)

        # Use provided system prompt or mode-specific default
        if system_prompt is None:
            system_prompt = self._get_default_system_prompt()

        # Ensure project directory exists
        project_dir.mkdir(parents=True, exist_ok=True)

        # Write settings file
        self._settings_file = project_dir / ".claude_settings.json"
        with open(self._settings_file, "w") as f:
            json.dump(security_settings, f, indent=2)

        self._print_session_info(project_dir, mcp_servers)

        # Create the client
        self._client = ClaudeSDKClient(
            options=ClaudeAgentOptions(
                model=use_model,
                system_prompt=system_prompt,
                allowed_tools=[
                    *BUILTIN_TOOLS,
                    *mcp_tools,
                ],
                mcp_servers=mcp_servers,
                hooks={
                    "PreToolUse": [
                        HookMatcher(matcher="Bash", hooks=[bash_security_hook]),
                    ],
                },
                max_turns=1000,
                cwd=str(project_dir.resolve()),
                settings=str(self._settings_file.resolve()),
            )
        )

    def _create_security_settings(self, mcp_tools: list[str]) -> dict[str, Any]:
        """
        Create security settings based on operating mode.

        Args:
            mcp_tools: List of MCP tool names to allow

        Returns:
            Security settings dict
        """
        if self._mode == "extend":
            # Extension mode: read entire project, write within project
            return {
                "sandbox": {"enabled": True, "autoAllowBashIfSandboxed": True},
                "permissions": {
                    "defaultMode": "acceptEdits",
                    "allow": [
                        # Read access to entire project (for understanding existing code)
                        "Read(./**)",
                        "Read(../**)",  # Allow reading parent directories too
                        # Write access restricted to project directory
                        "Write(./**)",
                        "Edit(./**)",
                        # Search access for exploration
                        "Glob(./**)",
                        "Glob(../**)",
                        "Grep(./**)",
                        "Grep(../**)",
                        # Bash and MCP tools
                        "Bash(*)",
                        *mcp_tools,
                    ],
                },
            }
        else:
            # Greenfield mode: strict permissions to project directory only
            return {
                "sandbox": {"enabled": True, "autoAllowBashIfSandboxed": True},
                "permissions": {
                    "defaultMode": "acceptEdits",
                    "allow": [
                        "Read(./**)",
                        "Write(./**)",
                        "Edit(./**)",
                        "Glob(./**)",
                        "Grep(./**)",
                        "Bash(*)",
                        *mcp_tools,
                    ],
                },
            }

    def _get_default_system_prompt(self) -> str:
        """Get mode-specific default system prompt."""
        if self._mode == "extend":
            return (
                "You are an expert full-stack developer extending an existing codebase. "
                "Follow existing patterns and code style. Make minimal, focused changes."
            )
        else:
            return "You are an expert full-stack developer building a production-quality web application."

    def _print_session_info(
        self, project_dir: Path, mcp_servers: dict[str, Any]
    ) -> None:
        """Print session configuration info."""
        print(f"Mode: {self._mode}")
        print(f"Created security settings at {self._settings_file}")
        print("   - Sandbox enabled (OS-level bash isolation)")
        if self._mode == "extend":
            print("   - Read access: project and parent directories")
            print(f"   - Write access: {project_dir.resolve()}")
        else:
            print(f"   - Filesystem restricted to: {project_dir.resolve()}")
        print("   - Bash commands restricted to allowlist (see security.py)")
        mcp_names = ", ".join(mcp_servers.keys())
        print(f"   - MCP servers: {mcp_names}")
        print()

    async def run(self, prompt: str) -> AsyncIterator[Any]:
        """
        Execute prompt and yield response events.

        Sends the prompt to Claude and yields message events as they arrive.

        Args:
            prompt: The user prompt to send

        Yields:
            Claude SDK message objects (AssistantMessage, UserMessage, etc.)

        Raises:
            RuntimeError: If create_session() hasn't been called
        """
        if self._client is None:
            raise RuntimeError("Must call create_session() before run()")

        # Send the query
        await self._client.query(prompt)

        # Yield response messages
        async for msg in self._client.receive_response():
            yield msg

    async def close(self) -> None:
        """Clean up resources."""
        if self._client is not None:
            # ClaudeSDKClient uses async context manager for cleanup
            # but we can also just set to None since it doesn't hold
            # persistent connections between queries
            self._client = None

    async def __aenter__(self) -> "ClaudeProvider":
        """Async context manager entry."""
        if self._client is not None:
            await self._client.__aenter__()
        return self

    async def __aexit__(
        self,
        exc_type: Optional[type[BaseException]],
        exc_val: Optional[BaseException],
        exc_tb: Any,
    ) -> None:
        """Async context manager exit with graceful cleanup."""
        if self._client is not None:
            try:
                await self._client.__aexit__(exc_type, exc_val, exc_tb)
            except (BrokenPipeError, ConnectionResetError, OSError):
                # MCP subprocess may have already exited (e.g., after timeout or crash).
                # These errors are expected during cleanup and can be safely ignored.
                pass
            except Exception as e:
                # anyio raises ExceptionGroups for concurrent cleanup failures.
                # Check if this is an ExceptionGroup with only expected errors.
                if _is_expected_cleanup_error(e):
                    pass
                else:
                    raise
        await self.close()


def _is_expected_cleanup_error(exc: BaseException) -> bool:
    """
    Check if an exception is an expected MCP cleanup error.

    MCP stdio clients can raise various errors when the subprocess has
    already exited (timeout, crash, etc.). These are safe to ignore.

    Args:
        exc: The exception to check

    Returns:
        True if this is an expected cleanup error that can be ignored
    """
    # Direct connection errors
    if isinstance(exc, (BrokenPipeError, ConnectionResetError, OSError)):
        return True

    # GeneratorExit during async cleanup
    if isinstance(exc, GeneratorExit):
        return True

    # anyio wrapped errors (check by name to avoid import)
    exc_name = type(exc).__name__
    if exc_name in ("BrokenResourceError", "ClosedResourceError"):
        return True

    # ExceptionGroup (Python 3.11+) or BaseExceptionGroup from anyio
    # Use getattr to safely check for the 'exceptions' attribute
    sub_exceptions = getattr(exc, "exceptions", None)
    if sub_exceptions is not None:
        # Check if all sub-exceptions are expected cleanup errors
        for sub_exc in sub_exceptions:
            if not _is_expected_cleanup_error(sub_exc):
                return False
        return True

    return False
