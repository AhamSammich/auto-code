"""
Edit File Tool for Google ADK
=============================

Provides file editing capabilities for the Google ADK provider.
Uses exact string replacement for precise modifications.
"""

from pathlib import Path

from google.adk.tools import FunctionTool

from .base import validate_path


def create_edit_tool(project_dir: Path) -> FunctionTool:
    """
    Create an Edit file tool bound to the given project directory.

    Args:
        project_dir: The project directory for path validation

    Returns:
        A FunctionTool instance for editing files
    """

    def edit(
        file_path: str,
        old_string: str,
        new_string: str,
        occurrence: int = 0,
        replace_all: bool = False,
    ) -> str:
        """
        Modify files using exact string replacement.

        Replaces occurrences of old_string with new_string in the specified file.
        Supports targeting specific occurrences or replacing all matches.

        Args:
            file_path: Absolute path to the file to modify
            old_string: Exact string to find and replace
            new_string: Replacement string (must differ from old_string)
            occurrence: Which occurrence to replace (1-based). 0 = auto-detect.
                        If 0 and multiple matches exist, returns error with locations.
            replace_all: If True, replace all occurrences (ignores occurrence param)

        Returns:
            Success message with replacement count, or error message
        """
        # Validate old_string differs from new_string
        if old_string == new_string:
            return "Error: old_string and new_string must be different"

        # Validate old_string is not empty
        if not old_string:
            return "Error: old_string cannot be empty"

        # Validate path is within project directory
        is_valid, error_msg, resolved_path = validate_path(file_path, project_dir)
        if not is_valid:
            return error_msg

        # Check file exists
        if not resolved_path.exists():
            return f"Error: File not found: {file_path}"

        if not resolved_path.is_file():
            return f"Error: Path is not a file: {file_path}"

        try:
            # Read the current file content
            with open(resolved_path, "r", encoding="utf-8") as f:
                content = f.read()

            # Count occurrences
            count = content.count(old_string)

            if count == 0:
                return f"Error: old_string not found in {file_path}"

            # Handle replace_all mode
            if replace_all:
                new_content = content.replace(old_string, new_string)
                with open(resolved_path, "w", encoding="utf-8") as f:
                    f.write(new_content)
                return f"Successfully replaced {count} occurrence(s) in {file_path}"

            # Handle auto-detect mode (occurrence = 0)
            if occurrence == 0:
                if count == 1:
                    # Single match - replace it
                    new_content = content.replace(old_string, new_string)
                    with open(resolved_path, "w", encoding="utf-8") as f:
                        f.write(new_content)
                    return f"Successfully replaced 1 occurrence in {file_path}"
                else:
                    # Multiple matches - return error with line numbers
                    locations = _find_occurrence_locations(content, old_string)
                    location_str = ", ".join(f"line {loc}" for loc in locations)
                    return (
                        f"Error: old_string found {count} times in {file_path} "
                        f"(at {location_str}). "
                        f"Use 'occurrence' parameter (1-{count}) to specify which one, "
                        f"or 'replace_all=True' to replace all."
                    )

            # Handle specific occurrence mode
            if occurrence < 1 or occurrence > count:
                return (
                    f"Error: occurrence must be between 1 and {count} "
                    f"(found {count} matches)"
                )

            # Replace the specific occurrence
            new_content = _replace_nth_occurrence(
                content, old_string, new_string, occurrence
            )
            with open(resolved_path, "w", encoding="utf-8") as f:
                f.write(new_content)

            return f"Successfully replaced occurrence {occurrence} of {count} in {file_path}"

        except UnicodeDecodeError:
            return f"Error: Cannot edit binary file: {file_path}"
        except PermissionError:
            return f"Error: Permission denied: {file_path}"
        except Exception as e:
            return f"Error: Failed to edit file '{file_path}': {e}"

    return FunctionTool(edit)


def _find_occurrence_locations(content: str, substring: str) -> list[int]:
    """
    Find line numbers of all occurrences of a substring.

    Args:
        content: The text to search in
        substring: The substring to find

    Returns:
        List of 1-based line numbers where substring occurs
    """
    locations = []
    lines = content.splitlines(keepends=True)

    # Build position-to-line mapping
    line_starts = []
    pos = 0
    for i, line in enumerate(lines):
        line_starts.append(pos)
        pos += len(line)

    # Find all occurrences and map to line numbers
    start = 0
    while True:
        idx = content.find(substring, start)
        if idx == -1:
            break

        # Find which line this position is on
        line_num = 1
        for i, line_start in enumerate(line_starts):
            if line_start > idx:
                break
            line_num = i + 1

        locations.append(line_num)
        start = idx + 1

    return locations


def _replace_nth_occurrence(
    content: str,
    old_string: str,
    new_string: str,
    n: int,
) -> str:
    """
    Replace the nth occurrence of old_string with new_string.

    Args:
        content: The text to modify
        old_string: String to find
        new_string: Replacement string
        n: Which occurrence to replace (1-based)

    Returns:
        Modified content with nth occurrence replaced
    """
    # Find the position of the nth occurrence
    start = 0
    for _ in range(n):
        idx = content.find(old_string, start)
        if idx == -1:
            # Should not happen if caller validated properly
            return content
        start = idx + 1

    # idx now points to the start of the nth occurrence
    idx = content.find(old_string, start - 1)
    return content[:idx] + new_string + content[idx + len(old_string) :]
