"""
Tests for cleanup module.
"""

import json
import tempfile
from pathlib import Path

import pytest

from autonomous_coding.cleanup import (
    create_auto_code_dir,
    generate_summary,
    generate_timestamp,
    perform_cleanup,
)


def test_generate_timestamp():
    """Test timestamp generation format."""
    timestamp = generate_timestamp()
    assert len(timestamp) == 15  # YYYYMMDD-HHMMSS
    assert timestamp[8] == "-"
    assert timestamp[:8].isdigit()
    assert timestamp[9:].isdigit()


def test_create_auto_code_dir():
    """Test creation of .auto-code directory."""
    with tempfile.TemporaryDirectory() as tmpdir:
        project_dir = Path(tmpdir)
        auto_code_dir = create_auto_code_dir(project_dir)

        assert auto_code_dir.exists()
        assert auto_code_dir.parent.name == ".auto-code"
        assert auto_code_dir.name.count("_") == 0  # First run, no suffix


def test_create_auto_code_dir_with_existing():
    """Test creation with existing directory (adds suffix)."""
    with tempfile.TemporaryDirectory() as tmpdir:
        project_dir = Path(tmpdir)

        # Create first directory
        auto_code_dir1 = create_auto_code_dir(project_dir)
        assert auto_code_dir1.exists()

        # Create second directory with same timestamp (simulate concurrent creation)
        # Force it to use same base timestamp
        base_timestamp = auto_code_dir1.name
        auto_code_root = project_dir / ".auto-code"

        # Create a second directory manually with same name
        existing_dir = auto_code_root / base_timestamp
        existing_dir.mkdir(exist_ok=True)

        # Now try to create a new one - should get suffix
        from unittest.mock import patch

        with patch("autonomous_coding.cleanup.generate_timestamp") as mock_ts:
            mock_ts.return_value = base_timestamp
            auto_code_dir2 = create_auto_code_dir(project_dir)

        assert auto_code_dir2.exists()
        assert auto_code_dir2.name == f"{base_timestamp}_01"


def test_generate_summary():
    """Test summary generation."""
    with tempfile.TemporaryDirectory() as tmpdir:
        project_dir = Path(tmpdir)
        auto_code_root = project_dir / ".auto-code"
        auto_code_root.mkdir(parents=True)
        auto_code_dir = auto_code_root / "20250102-161400"
        auto_code_dir.mkdir()

        # Create preserved files
        (auto_code_dir / "feature_list.json").write_text("[]")
        (auto_code_dir / "app_spec.txt").write_text("Test spec")
        (auto_code_dir / "features_spec.txt").write_text("Features")
        (auto_code_dir / "codebase_analysis.md").write_text("Analysis")
        (auto_code_dir / "agent_output.log").write_text("Log content")

        summary = generate_summary(
            project_dir=project_dir,
            auto_code_dir=auto_code_dir,
            total_tests=100,
            passing_tests=80,
            blocked_tests=5,
            mode="greenfield",
            sessions=10,
            provider="claude",
            model="claude-sonnet-4-5-20250929",
            status="complete",
        )

        assert "# Auto-Code Session Summary" in summary
        assert "Total features: 100" in summary
        assert "Features implemented: 80 (80.0%)" in summary
        assert "Features blocked: 5" in summary
        assert "Total sessions: 10" in summary
        assert "Provider: claude" in summary
        assert "**Status:** COMPLETE" in summary
        assert "**Mode:** GREENFIELD" in summary
        assert "Debug log saved:" in summary


def test_perform_cleanup():
    """Test cleanup preserves correct files and deletes temp files."""
    with tempfile.TemporaryDirectory() as tmpdir:
        project_dir = Path(tmpdir)

        # Create files to preserve
        (project_dir / "feature_list.json").write_text(
            json.dumps(
                [
                    {"description": "Test 1", "passes": True},
                    {"description": "Test 2", "passes": False, "blocked": False},
                    {"description": "Test 3", "passes": False, "blocked": True},
                ]
            )
        )
        (project_dir / "app_spec.txt").write_text("Spec content")
        (project_dir / "features_spec.txt").write_text("Features content")
        (project_dir / "codebase_analysis.md").write_text("Analysis content")

        # Create files to delete
        (project_dir / "claude-progress.txt").write_text("Progress notes")
        (project_dir / "commit_msg").write_text("Commit message")
        (project_dir / "session1.txt").write_text("Session 1 output")
        (project_dir / "session2.txt").write_text("Session 2 output")

        # Run cleanup
        auto_code_dir = perform_cleanup(
            project_dir=project_dir,
            debug_log=False,
            log_content=None,
            sessions=5,
            mode="extend",
            provider="google",
            model="gemini-2-flash",
            status="blocked",
        )

        # Verify preserved files are in .auto-code/
        assert (auto_code_dir / "feature_list.json").exists()
        assert (auto_code_dir / "app_spec.txt").exists()
        assert (auto_code_dir / "features_spec.txt").exists()
        assert (auto_code_dir / "codebase_analysis.md").exists()

        # Verify deleted files are gone from project dir
        assert not (project_dir / "claude-progress.txt").exists()
        assert not (project_dir / "commit_msg").exists()
        assert not (project_dir / "session1.txt").exists()
        assert not (project_dir / "session2.txt").exists()

        # Verify summary was created
        summary = (auto_code_dir / "summary.md").read_text()
        assert "Total features: 3" in summary
        assert "Features implemented: 1 (33.3%)" in summary
        assert "Features blocked: 1" in summary
        assert "**Status:** BLOCKED" in summary
        assert "**Mode:** EXTEND" in summary


def test_perform_cleanup_with_debug_log():
    """Test cleanup with debug log enabled."""
    with tempfile.TemporaryDirectory() as tmpdir:
        project_dir = Path(tmpdir)

        # Create feature_list.json
        (project_dir / "feature_list.json").write_text(
            json.dumps([{"description": "Test", "passes": False}])
        )

        # Run cleanup with debug log
        log_content = "Full agent output for debugging"
        auto_code_dir = perform_cleanup(
            project_dir=project_dir,
            debug_log=True,
            log_content=log_content,
            sessions=1,
            mode="greenfield",
            provider="claude",
            model="claude-sonnet-4-5-20250929",
            status="complete",
        )

        # Verify log was saved
        log_path = auto_code_dir / "agent_output.log"
        assert log_path.exists()
        assert log_path.read_text() == log_content

        # Verify summary mentions debug log
        summary = (auto_code_dir / "summary.md").read_text()
        assert "Debug log saved:" in summary


def test_perform_cleanup_no_feature_list():
    """Test cleanup handles missing feature_list.json gracefully."""
    with tempfile.TemporaryDirectory() as tmpdir:
        project_dir = Path(tmpdir)

        # Run cleanup without feature_list.json
        auto_code_dir = perform_cleanup(
            project_dir=project_dir,
            debug_log=False,
            sessions=0,
            mode="greenfield",
            provider="claude",
            model="claude-sonnet-4-5-20250929",
            status="complete",
        )

        # Should still create summary with 0 tests
        summary = (auto_code_dir / "summary.md").read_text()
        assert "Total features: 0" in summary
        assert "Features implemented: 0 (0.0%)" in summary


def test_perform_cleanup_preserves_only_existing():
    """Test cleanup only preserves files that exist."""
    with tempfile.TemporaryDirectory() as tmpdir:
        project_dir = Path(tmpdir)

        # Create only feature_list.json
        (project_dir / "feature_list.json").write_text(
            json.dumps([{"description": "Test", "passes": True}])
        )

        # Run cleanup
        auto_code_dir = perform_cleanup(
            project_dir=project_dir,
            debug_log=False,
            sessions=1,
            mode="greenfield",
            provider="claude",
            model="claude-sonnet-4-5-20250929",
            status="complete",
        )

        # Verify only existing files are preserved
        assert (auto_code_dir / "feature_list.json").exists()
        assert not (auto_code_dir / "app_spec.txt").exists()
        assert not (auto_code_dir / "features_spec.txt").exists()
        assert not (auto_code_dir / "codebase_analysis.md").exists()


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
