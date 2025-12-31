"""
MCP Configuration Handling
==========================

Functions for loading and merging MCP server configurations.
"""

import json
import os
import re
from pathlib import Path
from typing import Any


def expand_env_vars(value: str) -> str:
    """
    Expand ${VAR} syntax in config values.

    Args:
        value: String potentially containing ${VAR} patterns

    Returns:
        String with environment variables expanded
    """
    pattern = r'\$\{([^}]+)\}'

    def replace(match: re.Match) -> str:
        var_name = match.group(1)
        return os.environ.get(var_name, f"${{{var_name}}}")

    return re.sub(pattern, replace, value)


def expand_env_vars_in_config(config: Any) -> Any:
    """
    Recursively expand environment variables in a config structure.

    Args:
        config: Config value (dict, list, or string)

    Returns:
        Config with all ${VAR} patterns expanded
    """
    if isinstance(config, str):
        return expand_env_vars(config)
    elif isinstance(config, dict):
        return {k: expand_env_vars_in_config(v) for k, v in config.items()}
    elif isinstance(config, list):
        return [expand_env_vars_in_config(item) for item in config]
    return config


def load_mcp_config(config_path: Path) -> dict:
    """
    Load and validate MCP config from JSON file.

    Expected format:
    {
        "servers": {
            "server_name": {
                "command": "npx",
                "args": ["server-package"],
                "env": {"VAR": "value"}  // optional
            }
        },
        "allowed_tools": [
            "mcp__server_name__tool_name"
        ]
    }

    Args:
        config_path: Path to JSON config file

    Returns:
        Validated config dict with env vars expanded

    Raises:
        ValueError: If config is invalid
    """
    with open(config_path) as f:
        config = json.load(f)

    # Validate required fields
    if "servers" not in config:
        raise ValueError(f"MCP config must have 'servers' field: {config_path}")

    if "allowed_tools" not in config:
        raise ValueError(f"MCP config must have 'allowed_tools' field: {config_path}")

    if not isinstance(config["servers"], dict):
        raise ValueError(f"'servers' must be a dict: {config_path}")

    if not isinstance(config["allowed_tools"], list):
        raise ValueError(f"'allowed_tools' must be a list: {config_path}")

    # Validate each server has required fields (either command-based or http-based)
    for name, server in config["servers"].items():
        has_command = "command" in server
        has_http = server.get("type") == "http" and "url" in server
        if not has_command and not has_http:
            raise ValueError(
                f"Server '{name}' must have either 'command' field (for subprocess) "
                f"or 'type: http' with 'url' field (for HTTP): {config_path}"
            )

    # Expand environment variables
    config = expand_env_vars_in_config(config)

    return config


def get_default_mcp_config() -> tuple[dict, list]:
    """
    Get the default MCP configuration (Puppeteer).

    Returns:
        (servers_dict, tools_list)
    """
    servers = {
        "puppeteer": {"command": "npx", "args": ["puppeteer-mcp-server"]}
    }

    tools = [
        "mcp__puppeteer__puppeteer_navigate",
        "mcp__puppeteer__puppeteer_screenshot",
        "mcp__puppeteer__puppeteer_click",
        "mcp__puppeteer__puppeteer_fill",
        "mcp__puppeteer__puppeteer_select",
        "mcp__puppeteer__puppeteer_hover",
        "mcp__puppeteer__puppeteer_evaluate",
    ]

    return servers, tools


def merge_mcp_configs(additional_config: dict | None) -> tuple[dict, list]:
    """
    Merge additional MCP config with defaults.

    Args:
        additional_config: Loaded config dict, or None for defaults only

    Returns:
        (merged_servers, merged_tools)
    """
    default_servers, default_tools = get_default_mcp_config()

    if additional_config is None:
        return default_servers, default_tools

    # Merge servers (additional takes precedence for same name)
    merged_servers = {**default_servers, **additional_config["servers"]}

    # Merge tools (combine both lists, deduplicate)
    merged_tools = list(set(default_tools + additional_config["allowed_tools"]))

    return merged_servers, merged_tools
