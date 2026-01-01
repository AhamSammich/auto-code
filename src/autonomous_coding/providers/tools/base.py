"""
Base Utilities for Google ADK Tools
===================================

Common utilities for path validation, file type detection, and output formatting.
These utilities are shared across all built-in tools.
"""

import mimetypes
import os
from pathlib import Path
from typing import Tuple


# Maximum characters for output truncation
MAX_OUTPUT_CHARS = 30000

# Maximum characters per line before truncation
MAX_LINE_CHARS = 2000

# Image MIME type prefixes
IMAGE_MIME_PREFIXES = ("image/",)

# Binary file detection - check first N bytes for null bytes
BINARY_CHECK_BYTES = 8192


def validate_path(
    file_path: str,
    project_dir: Path,
) -> Tuple[bool, str, Path]:
    """
    Validate that a path is within the project directory.

    Prevents path traversal attacks by resolving the path and checking
    it remains within the project directory.

    Args:
        file_path: The path to validate (can be relative or absolute)
        project_dir: The project directory that paths must be within

    Returns:
        Tuple of (is_valid, error_message, resolved_path)
        - is_valid: True if path is valid and within project
        - error_message: Error description if invalid, empty string if valid
        - resolved_path: The resolved absolute path (or Path() if invalid)
    """
    try:
        # Convert to Path and resolve
        path = Path(file_path)

        # If relative, make it relative to project_dir
        if not path.is_absolute():
            path = project_dir / path

        # Resolve to get absolute path (follows symlinks)
        resolved = path.resolve()

        # Ensure resolved path is within project directory
        project_resolved = project_dir.resolve()

        # Check if the resolved path starts with project directory
        try:
            resolved.relative_to(project_resolved)
            return True, "", resolved
        except ValueError:
            return (
                False,
                f"Error: Access denied - path outside project directory: {file_path}",
                Path(),
            )

    except Exception as e:
        return False, f"Error: Invalid path '{file_path}': {e}", Path()


def is_binary_file(file_path: Path) -> bool:
    """
    Check if a file is binary (non-text).

    Uses null byte detection in the first few KB of the file.

    Args:
        file_path: Path to the file to check

    Returns:
        True if file appears to be binary, False if text
    """
    try:
        with open(file_path, "rb") as f:
            chunk = f.read(BINARY_CHECK_BYTES)
            # Check for null bytes (common in binary files)
            if b"\x00" in chunk:
                return True
            return False
    except Exception:
        # If we can't read it, assume binary for safety
        return True


def is_image_file(file_path: Path) -> bool:
    """
    Check if a file is an image based on MIME type.

    Args:
        file_path: Path to the file to check

    Returns:
        True if file is an image, False otherwise
    """
    mime_type = get_mime_type(file_path)
    return mime_type.startswith(IMAGE_MIME_PREFIXES)


def get_mime_type(file_path: Path) -> str:
    """
    Get the MIME type for a file.

    Args:
        file_path: Path to the file

    Returns:
        MIME type string (e.g., "image/png", "text/plain")
        Returns "application/octet-stream" if type cannot be determined
    """
    mime_type, _ = mimetypes.guess_type(str(file_path))
    return mime_type or "application/octet-stream"


def truncate_output(text: str, max_chars: int = MAX_OUTPUT_CHARS) -> str:
    """
    Truncate output text if it exceeds the maximum length.

    Args:
        text: The text to potentially truncate
        max_chars: Maximum number of characters allowed

    Returns:
        Original text if within limit, otherwise truncated with indicator
    """
    if len(text) <= max_chars:
        return text

    truncated = text[:max_chars]
    return f"{truncated}\n\n[Output truncated - exceeded {max_chars} characters]"


def truncate_line(line: str, max_chars: int = MAX_LINE_CHARS) -> str:
    """
    Truncate a single line if it exceeds the maximum length.

    Args:
        line: The line to potentially truncate
        max_chars: Maximum number of characters allowed

    Returns:
        Original line if within limit, otherwise truncated with indicator
    """
    if len(line) <= max_chars:
        return line

    return f"{line[:max_chars]}[truncated]"


def human_readable_size(size_bytes: int) -> str:
    """
    Convert bytes to human-readable size string.

    Args:
        size_bytes: Size in bytes

    Returns:
        Human-readable size string (e.g., "1.2K", "5.3M", "2.1G")
    """
    if size_bytes < 0:
        return "0B"

    size_float = float(size_bytes)
    for unit in ["B", "K", "M", "G", "T"]:
        if abs(size_float) < 1024.0:
            if unit == "B":
                return f"{int(size_float)}{unit}"
            return f"{size_float:.1f}{unit}"
        size_float /= 1024.0

    return f"{size_float:.1f}P"


def format_with_line_numbers(
    content: str,
    offset: int = 0,
    limit: int = 2000,
) -> str:
    """
    Format file content with line numbers (cat -n style).

    Args:
        content: The file content
        offset: Line number to start from (0-based)
        limit: Maximum number of lines to include

    Returns:
        Formatted content with line numbers
    """
    lines = content.splitlines()

    # Apply offset and limit
    selected_lines = lines[offset : offset + limit]

    # Format with line numbers
    result_lines = []
    for i, line in enumerate(selected_lines):
        line_num = offset + i + 1  # 1-based line numbers
        truncated_line = truncate_line(line)
        result_lines.append(f"{line_num:6d}\t{truncated_line}")

    return "\n".join(result_lines)
