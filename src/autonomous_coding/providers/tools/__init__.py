"""
Built-in Tools for Google ADK Provider
======================================

Provides file and bash tools for the Google ADK provider.
These tools mirror the functionality of Claude Agent SDK's built-in tools.
"""

from pathlib import Path
from typing import Any, Optional

from autonomous_coding.process_tracker import ProcessTracker

from .bash import create_bash_tool
from .edit import create_edit_tool
from .glob_tool import create_glob_tool
from .grep import create_grep_tool
from .list import create_list_tool
from .read import create_read_tool
from .write import create_write_tool


def create_builtin_tools(
    project_dir: Path,
    process_tracker: Optional[ProcessTracker] = None,
) -> list[Any]:
    """
    Create all built-in tools for the Google ADK provider.

    Args:
        project_dir: The project directory for path validation and working directory
        process_tracker: Optional tracker to record background process PIDs

    Returns:
        List of FunctionTool instances for use with Google ADK Agent
    """
    return [
        create_read_tool(project_dir),
        create_write_tool(project_dir),
        create_edit_tool(project_dir),
        create_list_tool(project_dir),
        create_glob_tool(project_dir),
        create_grep_tool(project_dir),
        create_bash_tool(project_dir, process_tracker),
    ]


__all__ = [
    "create_builtin_tools",
    "create_bash_tool",
    "create_edit_tool",
    "create_glob_tool",
    "create_grep_tool",
    "create_list_tool",
    "create_read_tool",
    "create_write_tool",
]
