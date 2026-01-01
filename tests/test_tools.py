"""
Tests for Google ADK Built-in Tools
===================================

Tests for the file and bash tools used by the Google ADK provider.
These tests verify path validation, file operations, and security.
"""

import os
import tempfile
from pathlib import Path

import pytest

# Import the base utilities (no google.adk dependency)
from autonomous_coding.providers.tools.base import (
    format_with_line_numbers,
    human_readable_size,
    is_binary_file,
    truncate_line,
    truncate_output,
    validate_path,
)


class TestValidatePath:
    """Tests for path validation security."""

    def test_valid_absolute_path(self, tmp_path: Path) -> None:
        """Absolute path within project should be allowed."""
        test_file = tmp_path / "test.txt"
        test_file.write_text("content")

        is_valid, error_msg, resolved = validate_path(str(test_file), tmp_path)

        assert is_valid is True
        assert error_msg == ""
        assert resolved == test_file.resolve()

    def test_valid_relative_path(self, tmp_path: Path) -> None:
        """Relative path within project should be allowed."""
        test_file = tmp_path / "subdir" / "test.txt"
        test_file.parent.mkdir()
        test_file.write_text("content")

        is_valid, error_msg, resolved = validate_path("subdir/test.txt", tmp_path)

        assert is_valid is True
        assert error_msg == ""
        assert resolved == test_file.resolve()

    def test_path_traversal_blocked(self, tmp_path: Path) -> None:
        """Path traversal attempts should be blocked."""
        is_valid, error_msg, resolved = validate_path("../../../etc/passwd", tmp_path)

        assert is_valid is False
        assert "outside project directory" in error_msg

    def test_symlink_escape_blocked(self, tmp_path: Path) -> None:
        """Symlinks escaping project directory should be blocked."""
        # Create a symlink pointing outside the project
        link = tmp_path / "escape_link"
        link.symlink_to("/etc")

        is_valid, error_msg, resolved = validate_path(str(link / "passwd"), tmp_path)

        assert is_valid is False
        assert "outside project directory" in error_msg

    def test_empty_path_uses_project_dir(self, tmp_path: Path) -> None:
        """Empty path should resolve to project directory."""
        is_valid, error_msg, resolved = validate_path("", tmp_path)

        assert is_valid is True
        assert resolved == tmp_path.resolve()

    def test_dot_path_uses_project_dir(self, tmp_path: Path) -> None:
        """Dot path should resolve to project directory."""
        is_valid, error_msg, resolved = validate_path(".", tmp_path)

        assert is_valid is True
        assert resolved == tmp_path.resolve()


class TestTruncation:
    """Tests for output truncation utilities."""

    def test_truncate_output_short_text(self) -> None:
        """Short text should not be truncated."""
        text = "Hello, world!"
        result = truncate_output(text, max_chars=100)
        assert result == text

    def test_truncate_output_long_text(self) -> None:
        """Long text should be truncated with indicator."""
        text = "x" * 200
        result = truncate_output(text, max_chars=100)

        assert len(result) < 200
        assert "[Output truncated" in result

    def test_truncate_output_exact_boundary(self) -> None:
        """Text at exact boundary should not be truncated."""
        text = "x" * 100
        result = truncate_output(text, max_chars=100)
        assert result == text

    def test_truncate_line_short(self) -> None:
        """Short line should not be truncated."""
        line = "short line"
        result = truncate_line(line, max_chars=100)
        assert result == line

    def test_truncate_line_long(self) -> None:
        """Long line should be truncated with indicator."""
        line = "x" * 200
        result = truncate_line(line, max_chars=100)

        assert len(result) < 200
        assert "[truncated]" in result


class TestHumanReadableSize:
    """Tests for human-readable file size formatting."""

    def test_bytes(self) -> None:
        """Small sizes should show bytes."""
        assert human_readable_size(0) == "0B"
        assert human_readable_size(500) == "500B"
        assert human_readable_size(1023) == "1023B"

    def test_kilobytes(self) -> None:
        """Kilobyte-range sizes should show K."""
        assert human_readable_size(1024) == "1.0K"
        assert human_readable_size(1536) == "1.5K"

    def test_megabytes(self) -> None:
        """Megabyte-range sizes should show M."""
        assert human_readable_size(1024 * 1024) == "1.0M"
        assert human_readable_size(1024 * 1024 * 5) == "5.0M"

    def test_gigabytes(self) -> None:
        """Gigabyte-range sizes should show G."""
        assert human_readable_size(1024**3) == "1.0G"

    def test_negative_size(self) -> None:
        """Negative size should return 0B."""
        assert human_readable_size(-100) == "0B"


class TestFormatWithLineNumbers:
    """Tests for line number formatting."""

    def test_basic_formatting(self) -> None:
        """Content should be formatted with line numbers."""
        content = "line one\nline two\nline three"
        result = format_with_line_numbers(content)

        lines = result.splitlines()
        assert len(lines) == 3
        assert "1\t" in lines[0]
        assert "line one" in lines[0]
        assert "2\t" in lines[1]
        assert "3\t" in lines[2]

    def test_offset_parameter(self) -> None:
        """Offset should skip initial lines."""
        content = "line one\nline two\nline three"
        result = format_with_line_numbers(content, offset=1)

        lines = result.splitlines()
        assert len(lines) == 2
        # Line numbers should still be 2 and 3 (1-based from original)
        assert "2\t" in lines[0]
        assert "line two" in lines[0]

    def test_limit_parameter(self) -> None:
        """Limit should restrict number of lines."""
        content = "line one\nline two\nline three\nline four"
        result = format_with_line_numbers(content, limit=2)

        lines = result.splitlines()
        assert len(lines) == 2

    def test_empty_content(self) -> None:
        """Empty content should return empty string."""
        result = format_with_line_numbers("")
        assert result == ""

    def test_long_line_truncation(self) -> None:
        """Long lines should be truncated."""
        content = "x" * 3000
        result = format_with_line_numbers(content)

        # Should have truncation indicator
        assert "[truncated]" in result


class TestIsBinaryFile:
    """Tests for binary file detection."""

    def test_text_file(self, tmp_path: Path) -> None:
        """Text files should not be detected as binary."""
        text_file = tmp_path / "text.txt"
        text_file.write_text("Hello, world!\nThis is text.")

        assert is_binary_file(text_file) is False

    def test_binary_file(self, tmp_path: Path) -> None:
        """Files with null bytes should be detected as binary."""
        binary_file = tmp_path / "binary.bin"
        binary_file.write_bytes(b"Hello\x00World")

        assert is_binary_file(binary_file) is True

    def test_nonexistent_file(self, tmp_path: Path) -> None:
        """Non-existent files should be treated as binary (safe default)."""
        nonexistent = tmp_path / "does_not_exist.txt"
        assert is_binary_file(nonexistent) is True


class TestEditToolLogic:
    """Tests for edit tool occurrence detection logic."""

    def test_find_occurrence_locations(self) -> None:
        """Test finding line numbers of occurrences."""
        from autonomous_coding.providers.tools.edit import _find_occurrence_locations

        content = "hello world\nhello again\ngoodbye\nhello final"
        locations = _find_occurrence_locations(content, "hello")

        assert locations == [1, 2, 4]

    def test_replace_nth_occurrence(self) -> None:
        """Test replacing specific occurrence."""
        from autonomous_coding.providers.tools.edit import _replace_nth_occurrence

        content = "hello hello hello"

        result1 = _replace_nth_occurrence(content, "hello", "HI", 1)
        assert result1 == "HI hello hello"

        result2 = _replace_nth_occurrence(content, "hello", "HI", 2)
        assert result2 == "hello HI hello"

        result3 = _replace_nth_occurrence(content, "hello", "HI", 3)
        assert result3 == "hello hello HI"


class TestGrepSortLogic:
    """Tests for grep output sorting logic."""

    def test_sort_matches_by_mtime(self, tmp_path: Path) -> None:
        """Test sorting grep matches by file modification time."""
        from autonomous_coding.providers.tools.grep import _sort_matches_by_mtime

        # Create files with different mtimes
        file1 = tmp_path / "old.txt"
        file2 = tmp_path / "new.txt"
        file1.write_text("content")
        file2.write_text("content")

        # Set different mtimes (old.txt older than new.txt)
        old_mtime = 1000000000
        new_mtime = 2000000000
        os.utime(file1, (old_mtime, old_mtime))
        os.utime(file2, (new_mtime, new_mtime))

        # Simulate grep output
        output = "old.txt:1:match\nnew.txt:1:match"
        result = _sort_matches_by_mtime(output, tmp_path)

        # Newer file should come first
        lines = result.splitlines()
        assert "new.txt" in lines[0]
        assert "old.txt" in lines[1]


class TestBashValidation:
    """Tests for bash command validation (reuses security.py logic)."""

    def test_allowed_command(self) -> None:
        """Allowed commands should pass validation."""
        from autonomous_coding.providers.tools.bash import _validate_command

        is_allowed, error = _validate_command("ls -la")
        assert is_allowed is True
        assert error == ""

    def test_blocked_command(self) -> None:
        """Blocked commands should be rejected."""
        from autonomous_coding.providers.tools.bash import _validate_command

        is_allowed, error = _validate_command("rm -rf /")
        assert is_allowed is False
        assert "not in the allowed commands list" in error

    def test_chained_commands_all_allowed(self) -> None:
        """Chained allowed commands should pass."""
        from autonomous_coding.providers.tools.bash import _validate_command

        is_allowed, error = _validate_command("ls && pwd && git status")
        assert is_allowed is True

    def test_chained_commands_one_blocked(self) -> None:
        """Chained commands with one blocked should fail."""
        from autonomous_coding.providers.tools.bash import _validate_command

        is_allowed, error = _validate_command("ls && rm -rf / && pwd")
        assert is_allowed is False

    def test_pkill_allowed_process(self) -> None:
        """pkill should be allowed for development processes."""
        from autonomous_coding.providers.tools.bash import _validate_command

        is_allowed, error = _validate_command("pkill node")
        assert is_allowed is True

    def test_pkill_blocked_process(self) -> None:
        """pkill should be blocked for non-dev processes."""
        from autonomous_coding.providers.tools.bash import _validate_command

        is_allowed, error = _validate_command("pkill systemd")
        assert is_allowed is False

    def test_chmod_plus_x_allowed(self) -> None:
        """chmod +x should be allowed."""
        from autonomous_coding.providers.tools.bash import _validate_command

        is_allowed, error = _validate_command("chmod +x script.sh")
        assert is_allowed is True

    def test_chmod_777_blocked(self) -> None:
        """chmod with other modes should be blocked."""
        from autonomous_coding.providers.tools.bash import _validate_command

        is_allowed, error = _validate_command("chmod 777 script.sh")
        assert is_allowed is False
