"""
Google ADK Provider
===================

Provider implementation for Google Agent Development Kit (ADK).
Uses Gemini models with the ADK framework for agent sessions.
"""

import os
from pathlib import Path
from typing import Any, AsyncIterator, Optional

from autonomous_coding.providers.base import BaseProvider


# Default model for Google provider
DEFAULT_GOOGLE_MODEL = "gemini-3-flash-preview"


class GoogleProvider(BaseProvider):
    """
    Google ADK provider implementation.

    Uses Google's Agent Development Kit to run agent sessions with
    Gemini models, tool use, and security callbacks.
    """

    def __init__(self, mode: str = "greenfield") -> None:
        """
        Initialize Google provider.

        Args:
            mode: Operating mode - "greenfield" (new project) or "extend" (existing project)
        """
        self._mode = mode
        self._runner: Any = None
        self._agent: Any = None
        self._session_service: Any = None
        self._session_id: Optional[str] = None
        self._project_dir: Optional[Path] = None

    @property
    def name(self) -> str:
        """Provider name identifier."""
        return "google"

    @property
    def default_model(self) -> str:
        """Default model for Google provider."""
        return DEFAULT_GOOGLE_MODEL

    @property
    def supported_features(self) -> set[str]:
        """Set of features supported by Google provider."""
        return {
            "mcp",
            "tool_use",
            "streaming",
            # Note: 'thinking' not yet confirmed for Gemini via ADK
            # Note: 'security_hooks' via before_tool_callback
        }

    def validate_auth(self) -> bool:
        """
        Check if Google authentication credentials are available.

        Returns:
            True if credentials are available

        Raises:
            ValueError: If no credentials are found
        """
        if os.environ.get("GOOGLE_API_KEY"):
            return True
        raise ValueError(
            "No authentication found. Set:\n"
            "  - GOOGLE_API_KEY (API key from Google AI Studio)"
        )

    async def create_session(
        self,
        project_dir: Path,
        model: Optional[str] = None,
        system_prompt: Optional[str] = None,
        mcp_config: Optional[dict[str, Any]] = None,
    ) -> None:
        """
        Initialize a Google ADK agent session.

        Creates an LlmAgent with Runner, session service, and security callbacks.

        Args:
            project_dir: Project directory path for file operations
            model: Model identifier (uses default_model if None)
            system_prompt: System prompt for the agent (uses mode default if None)
            mcp_config: MCP configuration dict with 'servers' and 'allowed_tools'
        """
        # Import here to avoid import errors if ADK not installed
        try:
            from google.adk.agents import LlmAgent
            from google.adk.runners import Runner
            from google.adk.sessions import InMemorySessionService
        except ImportError as e:
            raise ImportError(
                "Google ADK not installed. Install with:\n"
                "  pip install google-adk\n"
                f"Original error: {e}"
            ) from e

        # Validate authentication
        self.validate_auth()

        self._project_dir = project_dir
        use_model = model or self.default_model

        # Ensure project directory exists
        project_dir.mkdir(parents=True, exist_ok=True)

        # Use provided system prompt or mode-specific default
        if system_prompt is None:
            system_prompt = self._get_default_system_prompt()

        # Reset process tracker for new session
        self.process_tracker.reset()

        # Build tools list
        tools = self._build_tools(mcp_config)

        # Create the security callback
        security_callback = self._create_security_callback()

        # Create the agent
        self._agent = LlmAgent(
            name="autonomous_coder",
            model=use_model,
            instruction=system_prompt,
            tools=tools,
            before_tool_callback=security_callback,
        )

        # Create session service and runner
        self._session_service = InMemorySessionService()
        self._runner = Runner(
            agent=self._agent,
            app_name="auto-code",
            session_service=self._session_service,
        )

        # Create a new session
        session = await self._session_service.create_session(
            app_name="auto-code",
            user_id="autonomous_agent",
        )
        self._session_id = session.id

        self._print_session_info(project_dir, use_model)

    def _get_default_system_prompt(self) -> str:
        """Get mode-specific default system prompt."""
        if self._mode == "extend":
            return (
                "You are an expert full-stack developer extending an existing codebase. "
                "Follow existing patterns and code style. Make minimal, focused changes. "
                f"Working directory: {self._project_dir}"
            )
        else:
            return (
                "You are an expert full-stack developer building a production-quality web application. "
                f"Working directory: {self._project_dir}"
            )

    def _build_tools(self, mcp_config: Optional[dict[str, Any]]) -> list[Any]:
        """
        Build the tools list for the agent.

        Includes built-in tools (read, write, edit, bash, etc.) and any
        MCP servers specified in the config.

        Args:
            mcp_config: MCP configuration dict with 'servers' key containing
                        server definitions (command, args, env, etc.)

        Returns:
            List of tools and toolsets for the agent
        """
        from google.adk.tools import McpToolset
        from google.adk.tools.mcp_tool.mcp_toolset import StdioServerParameters

        from autonomous_coding.providers.tools import create_builtin_tools

        # Start with built-in tools
        tools: list[Any] = []
        if self._project_dir:
            tools = create_builtin_tools(self._project_dir, self.process_tracker)
            print(f"   - Built-in tools: read, write, edit, list, glob, grep, bash")

        # Add MCP servers if configured
        if mcp_config:
            servers = mcp_config.get("servers", {})
            for server_name, server_config in servers.items():
                try:
                    # Build connection params from server config
                    command = server_config.get("command")
                    if not command:
                        print(
                            f"Warning: Skipping MCP server '{server_name}' - no command specified"
                        )
                        continue

                    args = server_config.get("args", [])
                    env = server_config.get("env")
                    cwd = str(self._project_dir) if self._project_dir else None

                    connection_params = StdioServerParameters(
                        command=command,
                        args=args,
                        env=env,
                        cwd=cwd,
                    )

                    # Create McpToolset for this server
                    toolset = McpToolset(
                        connection_params=connection_params,
                        tool_name_prefix=server_name,
                    )

                    tools.append(toolset)
                    print(
                        f"   - MCP server '{server_name}': {command} {' '.join(args)}"
                    )

                except Exception as e:
                    print(
                        f"Warning: Failed to configure MCP server '{server_name}': {e}"
                    )

        return tools

    def _create_security_callback(self) -> Any:
        """
        Create the security callback for tool validation.

        Uses the existing bash_security_hook logic wrapped in ADK's
        before_tool_callback format.

        Returns:
            Callback function for before_tool_callback
        """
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

        async def security_callback(
            callback_context: Any = None,  # CallbackContext from ADK
            tool: Any = None,  # BaseTool
            args: dict[str, Any] | None = None,  # Tool arguments (new ADK signature)
            tool_context: Any = None,  # ToolContext (legacy)
            **kwargs: Any,  # Accept any additional kwargs for forward compatibility
        ) -> Optional[dict[str, Any]]:
            """
            Security callback that validates tool calls before execution.

            ADK before_tool_callback signature varies by version. This accepts
            both legacy and new signatures via flexible parameters.

            Args:
                callback_context: ADK callback context (new signature)
                tool: The BaseTool instance being called
                args: Tool arguments dict (new signature, was 'tool_input')
                tool_context: ADK tool context (legacy)
                **kwargs: Additional arguments for forward compatibility

            Returns:
                None to allow the tool call, or a dict with result to skip execution
            """
            # Handle both old and new ADK signatures
            tool_input = args if args is not None else kwargs.get("tool_input", {})
            if tool_input is None:
                tool_input = {}

            # Get tool name from the tool object
            tool_name = getattr(tool, "name", "").lower() if tool else ""

            # Only validate Bash-like tools
            if tool_name not in ("bash", "shell", "execute", "run_command"):
                return None

            command = (
                tool_input.get("command", "") if isinstance(tool_input, dict) else ""
            )
            if not command:
                return None

            # Extract all commands from the command string
            commands = extract_commands(command)

            if not commands:
                # Could not parse - fail safe by blocking
                return {
                    "error": f"Could not parse command for security validation: {command}",
                    "blocked": True,
                }

            # Split into segments for per-command validation
            segments = split_command_segments(command)

            # Check each command against the allowlist
            for cmd in commands:
                if cmd not in ALLOWED_COMMANDS:
                    return {
                        "error": f"Command '{cmd}' is not in the allowed commands list",
                        "blocked": True,
                    }

                # Additional validation for sensitive commands
                if cmd in COMMANDS_NEEDING_EXTRA_VALIDATION:
                    # Find the specific segment containing this command
                    cmd_segment = get_command_for_validation(cmd, segments)
                    if not cmd_segment:
                        cmd_segment = command  # Fallback to full command

                    if cmd == "pkill":
                        allowed, reason = validate_pkill_command(cmd_segment)
                        if not allowed:
                            return {"error": reason, "blocked": True}
                    elif cmd == "chmod":
                        allowed, reason = validate_chmod_command(cmd_segment)
                        if not allowed:
                            return {"error": reason, "blocked": True}
                    elif cmd == "init.sh":
                        allowed, reason = validate_init_script(cmd_segment)
                        if not allowed:
                            return {"error": reason, "blocked": True}

            # Allow the tool call
            return None

        return security_callback

    def _print_session_info(self, project_dir: Path, model: str) -> None:
        """Print session configuration info."""
        print(f"Provider: Google ADK")
        print(f"Model: {model}")
        print(f"Mode: {self._mode}")
        print(f"Project directory: {project_dir.resolve()}")
        print(f"Session ID: {self._session_id}")
        print()

    async def run(self, prompt: str) -> AsyncIterator[Any]:
        """
        Execute prompt and yield response events.

        Sends the prompt to the Gemini model via ADK Runner and
        yields events as they arrive.

        Args:
            prompt: The user prompt to send

        Yields:
            ADK event objects

        Raises:
            RuntimeError: If create_session() hasn't been called
        """
        if self._runner is None or self._session_id is None:
            raise RuntimeError("Must call create_session() before run()")

        # Import types for content creation
        from google.genai import types

        # Create content object from the prompt string
        content = types.Content(
            role="user",
            parts=[types.Part(text=prompt)],
        )

        # Run the agent and yield events
        async for event in self._runner.run_async(
            session_id=self._session_id,
            user_id="autonomous_agent",
            new_message=content,
        ):
            yield event

    async def close(self) -> None:
        """Clean up resources."""
        self._runner = None
        self._agent = None
        self._session_service = None
        self._session_id = None
