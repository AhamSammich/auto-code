"""
Claude SDK Client Configuration
===============================

Functions for creating and configuring the Claude Agent SDK client.
"""

import json
import os
from pathlib import Path
from typing import Optional

from claude_agent_sdk import ClaudeAgentOptions, ClaudeSDKClient
from claude_agent_sdk.types import HookMatcher

from autonomous_coding.security import bash_security_hook
from autonomous_coding.mcp import load_mcp_config, merge_mcp_configs


# Built-in tools
BUILTIN_TOOLS = [
    "Read",
    "Write",
    "Edit",
    "Glob",
    "Grep",
    "Bash",
]


def validate_auth() -> bool:
    """
    Validate that authentication environment variables are set.

    The SDK handles authentication internally from environment variables.
    This function just validates that at least one is defined.

    Returns:
        bool: True if authentication is available

    Raises:
        ValueError: If no authentication credentials are found
    """
    if os.environ.get("ANTHROPIC_API_KEY") or os.environ.get("CLAUDE_CODE_OAUTH_TOKEN"):
        return True
    raise ValueError(
        "No authentication found. Set either:\n"
        "  - ANTHROPIC_API_KEY (API key from console.anthropic.com)\n"
        "  - CLAUDE_CODE_OAUTH_TOKEN (run 'claude setup-token')"
    )


def create_client(
    project_dir: Path,
    model: str,
    mode: str = "greenfield",
    mcp_config_path: Optional[Path] = None,
) -> ClaudeSDKClient:
    """
    Create a Claude Agent SDK client with multi-layered security.

    Args:
        project_dir: Directory for the project
        model: Claude model to use
        mode: "greenfield" (new project, strict permissions) or
              "extend" (existing project, relaxed read permissions)
        mcp_config_path: Optional path to MCP configuration JSON file

    Returns:
        Configured ClaudeSDKClient

    Security layers (defense in depth):
    1. Sandbox - OS-level bash command isolation prevents filesystem escape
    2. Permissions - File operations restricted based on mode
    3. Security hooks - Bash commands validated against an allowlist
       (see security.py for ALLOWED_COMMANDS)
    """
    # Validate authentication is available (SDK handles it internally)
    validate_auth()

    # Load and merge MCP configurations
    additional_config = None
    if mcp_config_path:
        additional_config = load_mcp_config(mcp_config_path)
    mcp_servers, mcp_tools = merge_mcp_configs(additional_config)

    # Create security settings based on mode
    if mode == "extend":
        # Extension mode: read entire project, write within project
        security_settings = {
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
        system_prompt = (
            "You are an expert full-stack developer extending an existing codebase. "
            "Follow existing patterns and code style. Make minimal, focused changes."
        )
    else:
        # Greenfield mode: strict permissions to project directory only
        security_settings = {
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
        system_prompt = (
            "You are an expert full-stack developer building a production-quality web application."
        )

    # Ensure project directory exists before creating settings file
    project_dir.mkdir(parents=True, exist_ok=True)

    # Write settings to a file in the project directory
    settings_file = project_dir / ".claude_settings.json"
    with open(settings_file, "w") as f:
        json.dump(security_settings, f, indent=2)

    print(f"Mode: {mode}")
    print(f"Created security settings at {settings_file}")
    print("   - Sandbox enabled (OS-level bash isolation)")
    if mode == "extend":
        print(f"   - Read access: project and parent directories")
        print(f"   - Write access: {project_dir.resolve()}")
    else:
        print(f"   - Filesystem restricted to: {project_dir.resolve()}")
    print("   - Bash commands restricted to allowlist (see security.py)")
    mcp_names = ", ".join(mcp_servers.keys())
    print(f"   - MCP servers: {mcp_names}")
    print()

    return ClaudeSDKClient(
        options=ClaudeAgentOptions(
            model=model,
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
            settings=str(settings_file.resolve()),
        )
    )
