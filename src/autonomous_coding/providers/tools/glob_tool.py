"""
Glob Pattern Matching Tool for Google ADK
==========================================

Provides fast file pattern matching using ripgrep.
Respects .gitignore and returns results sorted by modification time.
"""

import os
import subprocess
from pathlib import Path

from google.adk.tools import FunctionTool

from .base import truncate_output, validate_path


def create_glob_tool(project_dir: Path) -> FunctionTool:
    """
    Create a Glob pattern matching tool bound to the given project directory.

    Args:
        project_dir: The project directory for path validation

    Returns:
        A FunctionTool instance for glob pattern matching
    """

    def glob(pattern: str, path: str = "") -> str:
        """
        Find files matching a glob pattern.

        Uses ripgrep for fast pattern matching. Respects .gitignore files.
        Returns matching file paths sorted by modification time (newest first).

        Args:
            pattern: Glob pattern to match (e.g., "**/*.py", "src/**/*.ts")
            path: Directory to search in. Defaults to project root if empty.

        Returns:
            Newline-separated list of matching file paths, or error message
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
            # Use ripgrep to find matching files
            # --files: print files that would be searched
            # -g: glob pattern
            # --sort-files: sort output
            result = subprocess.run(
                ["rg", "--files", "-g", pattern],
                cwd=str(resolved_path),
                capture_output=True,
                text=True,
                timeout=30,
            )

            if result.returncode != 0:
                # ripgrep returns 1 for no matches, 2 for errors
                if result.returncode == 1:
                    return f"No files matching '{pattern}' in {path or '.'}"
                if result.stderr:
                    return f"Error: {result.stderr.strip()}"
                return f"No files matching '{pattern}' in {path or '.'}"

            files = result.stdout.strip().split("\n")
            files = [f for f in files if f]  # Remove empty lines

            if not files:
                return f"No files matching '{pattern}' in {path or '.'}"

            # Sort files by modification time (newest first)
            files_with_mtime = []
            for f in files:
                file_path = resolved_path / f
                try:
                    mtime = file_path.stat().st_mtime
                    files_with_mtime.append((mtime, f))
                except (OSError, FileNotFoundError):
                    # If we can't stat it, use 0
                    files_with_mtime.append((0, f))

            files_with_mtime.sort(reverse=True, key=lambda x: x[0])
            sorted_files = [f for _, f in files_with_mtime]

            output = "\n".join(sorted_files)
            return truncate_output(output)

        except subprocess.TimeoutExpired:
            return "Error: Search timed out after 30 seconds"
        except FileNotFoundError:
            return (
                "Error: ripgrep (rg) not found. "
                "Please install ripgrep: https://github.com/BurntSushi/ripgrep"
            )
        except Exception as e:
            return f"Error: Failed to search for files: {e}"

    return FunctionTool(glob)
