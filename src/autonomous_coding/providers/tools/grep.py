"""
Grep Content Search Tool for Google ADK
========================================

Provides fast content search using ripgrep.
Supports regex patterns and file filtering.
"""

import subprocess
from pathlib import Path

from google.adk.tools import FunctionTool

from .base import truncate_output, validate_path


# Maximum number of matches to return
MAX_MATCHES = 100


def create_grep_tool(project_dir: Path) -> FunctionTool:
    """
    Create a Grep content search tool bound to the given project directory.

    Args:
        project_dir: The project directory for path validation

    Returns:
        A FunctionTool instance for content searching
    """

    def grep(pattern: str, path: str = "", include: str = "") -> str:
        """
        Search file contents using regular expressions.

        Uses ripgrep for fast regex searching. Respects .gitignore files.
        Returns file paths and line numbers with at least one match,
        sorted by modification time (newest first).

        Args:
            pattern: Regex pattern to search for (e.g., "def.*async", "TODO")
            path: Directory to search in. Defaults to project root if empty.
            include: Optional file pattern to filter (e.g., "*.py", "*.{ts,tsx}")

        Returns:
            Formatted list of matches with file:line:content, or error message
        """
        if not pattern:
            return "Error: pattern is required"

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
            # Build ripgrep command
            cmd = [
                "rg",
                "--line-number",  # Show line numbers
                "--with-filename",  # Show filenames
                "--max-count",
                str(MAX_MATCHES),  # Limit matches per file
                "--max-columns",
                "200",  # Truncate long lines
                "--max-columns-preview",  # Show preview for truncated lines
            ]

            # Add file filter if provided
            if include:
                cmd.extend(["-g", include])

            cmd.append(pattern)

            result = subprocess.run(
                cmd,
                cwd=str(resolved_path),
                capture_output=True,
                text=True,
                timeout=30,
            )

            if result.returncode != 0:
                # ripgrep returns 1 for no matches, 2 for errors
                if result.returncode == 1:
                    return f"No matches for '{pattern}' in {path or '.'}"
                if result.stderr:
                    # Check for common errors
                    stderr = result.stderr.strip()
                    if "regex parse error" in stderr:
                        return f"Error: Invalid regex pattern: {stderr}"
                    return f"Error: {stderr}"
                return f"No matches for '{pattern}' in {path or '.'}"

            output = result.stdout.strip()
            if not output:
                return f"No matches for '{pattern}' in {path or '.'}"

            # Parse matches and sort by file mtime
            matches = _sort_matches_by_mtime(output, resolved_path)

            return truncate_output(matches)

        except subprocess.TimeoutExpired:
            return "Error: Search timed out after 30 seconds"
        except FileNotFoundError:
            return (
                "Error: ripgrep (rg) not found. "
                "Please install ripgrep: https://github.com/BurntSushi/ripgrep"
            )
        except Exception as e:
            return f"Error: Failed to search for pattern: {e}"

    return FunctionTool(grep)


def _sort_matches_by_mtime(output: str, base_path: Path) -> str:
    """
    Sort grep output by file modification time (newest first).

    Args:
        output: Raw ripgrep output (file:line:content format)
        base_path: Base directory for resolving paths

    Returns:
        Sorted output with newest files first
    """
    # Group matches by file
    file_matches: dict[str, list[str]] = {}
    for line in output.splitlines():
        if not line:
            continue
        # Parse file:line:content format
        parts = line.split(":", 2)
        if len(parts) >= 2:
            file_path = parts[0]
            if file_path not in file_matches:
                file_matches[file_path] = []
            file_matches[file_path].append(line)

    # Sort files by mtime (newest first)
    files_with_mtime = []
    for file_path in file_matches.keys():
        full_path = base_path / file_path
        try:
            mtime = full_path.stat().st_mtime
        except (OSError, FileNotFoundError):
            mtime = 0
        files_with_mtime.append((mtime, file_path))

    files_with_mtime.sort(reverse=True, key=lambda x: x[0])

    # Rebuild output in sorted order
    sorted_lines = []
    for _, file_path in files_with_mtime:
        sorted_lines.extend(file_matches[file_path])

    return "\n".join(sorted_lines)
