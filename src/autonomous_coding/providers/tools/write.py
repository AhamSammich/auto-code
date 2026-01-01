"""
Write File Tool for Google ADK
==============================

Provides file writing capabilities for the Google ADK provider.
Creates new files or overwrites existing ones.
"""

from pathlib import Path

from google.adk.tools import FunctionTool

from .base import validate_path


def create_write_tool(project_dir: Path) -> FunctionTool:
    """
    Create a Write file tool bound to the given project directory.

    Args:
        project_dir: The project directory for path validation

    Returns:
        A FunctionTool instance for writing files
    """

    def write(file_path: str, content: str) -> str:
        """
        Create new files or overwrite existing ones.

        Creates parent directories automatically if they don't exist.
        Writes content using UTF-8 encoding.

        Args:
            file_path: Absolute path to the file to write
            content: Content to write to the file

        Returns:
            Success message with byte count, or error message
        """
        # Validate path is within project directory
        is_valid, error_msg, resolved_path = validate_path(file_path, project_dir)
        if not is_valid:
            return error_msg

        try:
            # Create parent directories if they don't exist
            parent_dir = resolved_path.parent
            if not parent_dir.exists():
                try:
                    parent_dir.mkdir(parents=True, exist_ok=True)
                except Exception as e:
                    return f"Error: Failed to create directory '{parent_dir}': {e}"

            # Write the file with UTF-8 encoding
            with open(resolved_path, "w", encoding="utf-8") as f:
                bytes_written = f.write(content)

            return f"Successfully wrote {bytes_written} bytes to {file_path}"

        except PermissionError:
            return f"Error: Permission denied: {file_path}"
        except IsADirectoryError:
            return f"Error: Path is a directory, not a file: {file_path}"
        except Exception as e:
            return f"Error: Failed to write file '{file_path}': {e}"

    return FunctionTool(write)
