"""
Read File Tool for Google ADK
=============================

Provides file reading capabilities for the Google ADK provider.
Supports text files with line numbers and images as base64 data URIs.
"""

import base64
from pathlib import Path
from typing import Any

from google.adk.tools import FunctionTool

from .base import (
    format_with_line_numbers,
    get_mime_type,
    is_binary_file,
    is_image_file,
    validate_path,
)


def create_read_tool(project_dir: Path) -> FunctionTool:
    """
    Create a Read file tool bound to the given project directory.

    Args:
        project_dir: The project directory for path validation

    Returns:
        A FunctionTool instance for reading files
    """

    def read(file_path: str, offset: int = 0, limit: int = 2000) -> str:
        """
        Read contents of a file.

        For text files, returns contents with line numbers (cat -n format).
        For images, returns a base64 data URI.
        For other binary files, returns an error.

        Args:
            file_path: Absolute path to the file to read
            offset: Line number to start reading from (0-based, default 0)
            limit: Maximum number of lines to read (default 2000)

        Returns:
            File contents formatted with line numbers, or base64 data URI for images
        """
        # Validate path is within project directory
        is_valid, error_msg, resolved_path = validate_path(file_path, project_dir)
        if not is_valid:
            return error_msg

        # Check if file exists
        if not resolved_path.exists():
            return f"Error: File not found: {file_path}"

        # Check if it's a file (not a directory)
        if not resolved_path.is_file():
            return f"Error: Not a file: {file_path}"

        try:
            # Handle image files - return base64 data URI
            if is_image_file(resolved_path):
                return _read_image_as_base64(resolved_path)

            # Handle binary files - return error
            if is_binary_file(resolved_path):
                return f"Error: Binary file - cannot display contents: {file_path}"

            # Handle text files
            return _read_text_file(resolved_path, offset, limit)

        except PermissionError:
            return f"Error: Permission denied: {file_path}"
        except Exception as e:
            return f"Error: Failed to read file '{file_path}': {e}"

    return FunctionTool(read)


def _read_image_as_base64(file_path: Path) -> str:
    """
    Read an image file and return as base64 data URI.

    Args:
        file_path: Path to the image file

    Returns:
        Base64 data URI string: data:<mime>;base64,<encoded_content>
    """
    mime_type = get_mime_type(file_path)

    with open(file_path, "rb") as f:
        content = f.read()

    encoded = base64.b64encode(content).decode("ascii")
    return f"data:{mime_type};base64,{encoded}"


def _read_text_file(file_path: Path, offset: int, limit: int) -> str:
    """
    Read a text file and return with line numbers.

    Args:
        file_path: Path to the text file
        offset: Line number to start from (0-based)
        limit: Maximum number of lines to read

    Returns:
        File contents with line numbers
    """
    # Try reading with UTF-8 first, fall back to latin-1
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            content = f.read()
    except UnicodeDecodeError:
        with open(file_path, "r", encoding="latin-1") as f:
            content = f.read()

    # Handle empty files
    if not content:
        return "(empty file)"

    return format_with_line_numbers(content, offset, limit)
