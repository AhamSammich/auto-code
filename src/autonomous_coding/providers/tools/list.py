"""
List Directory Tool for Google ADK
==================================

Provides directory listing capabilities for the Google ADK provider.
Shows files with type, size, and modification time like ls -la.
"""

import os
from datetime import datetime
from pathlib import Path

from google.adk.tools import FunctionTool

from .base import human_readable_size, truncate_output, validate_path


def create_list_tool(project_dir: Path) -> FunctionTool:
    """
    Create a List directory tool bound to the given project directory.

    Args:
        project_dir: The project directory for path validation

    Returns:
        A FunctionTool instance for listing directories
    """

    def list_directory(path: str = "", pattern: str = "") -> str:
        """
        List contents of a directory with detailed information.

        Returns entries sorted alphabetically, showing type (d=directory,
        f=file, l=symlink), size, modification time, and name.

        Args:
            path: Directory path to list. Defaults to project root if empty.
            pattern: Optional glob pattern to filter entries (e.g., "*.py")

        Returns:
            Formatted directory listing or error message
        """
        # Determine the target directory
        target_path = path if path else str(project_dir)

        # Validate path is within project directory
        is_valid, error_msg, resolved_path = validate_path(target_path, project_dir)
        if not is_valid:
            return error_msg

        # Check path exists
        if not resolved_path.exists():
            return f"Error: Directory not found: {path or '.'}"

        if not resolved_path.is_dir():
            return f"Error: Path is not a directory: {path or '.'}"

        try:
            # Get directory entries
            if pattern:
                entries = list(resolved_path.glob(pattern))
            else:
                entries = list(resolved_path.iterdir())

            # Sort entries alphabetically (directories first, then files)
            entries.sort(key=lambda p: (not p.is_dir(), p.name.lower()))

            if not entries:
                if pattern:
                    return f"No entries matching '{pattern}' in {path or '.'}"
                return f"Empty directory: {path or '.'}"

            # Format each entry
            lines = []
            for entry in entries:
                line = _format_entry(entry)
                lines.append(line)

            result = "\n".join(lines)
            return truncate_output(result)

        except PermissionError:
            return f"Error: Permission denied: {path or '.'}"
        except Exception as e:
            return f"Error: Failed to list directory '{path or '.'}': {e}"

    return FunctionTool(list_directory)


def _format_entry(entry: Path) -> str:
    """
    Format a single directory entry with type, size, mtime, and name.

    Args:
        entry: Path to the directory entry

    Returns:
        Formatted string like "f   1.2K  2024-01-15 10:30  filename.py"
    """
    try:
        stat = entry.lstat()  # Use lstat to not follow symlinks

        # Determine type
        if entry.is_symlink():
            entry_type = "l"
            # Get symlink target
            try:
                target = os.readlink(entry)
                name = f"{entry.name} -> {target}"
            except Exception:
                name = entry.name
        elif entry.is_dir():
            entry_type = "d"
            name = entry.name
        else:
            entry_type = "f"
            name = entry.name

        # Get size (0 for directories)
        if entry_type == "d":
            size_str = "   -"
        else:
            size_str = f"{human_readable_size(stat.st_size):>4}"

        # Get modification time
        mtime = datetime.fromtimestamp(stat.st_mtime)
        mtime_str = mtime.strftime("%Y-%m-%d %H:%M")

        return f"{entry_type}  {size_str}  {mtime_str}  {name}"

    except Exception as e:
        return f"?  ????  ????????????????  {entry.name} (error: {e})"
