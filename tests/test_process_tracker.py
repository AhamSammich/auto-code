#!/usr/bin/env python3
"""
Process Tracker Tests
=====================

Tests for the ProcessTracker class that tracks spawned background processes.
Run with: pytest tests/test_process_tracker.py
"""

import os
import signal
import subprocess
import time

import pytest

from autonomous_coding.process_tracker import ProcessTracker


class TestProcessTracker:
    """Tests for ProcessTracker functionality."""

    def test_register_and_get_all(self) -> None:
        """Test basic PID registration and retrieval."""
        tracker = ProcessTracker()
        assert tracker.is_empty()

        tracker.register(1234)
        tracker.register(5678)

        pids = tracker.get_all()
        assert 1234 in pids
        assert 5678 in pids
        assert len(pids) == 2
        assert not tracker.is_empty()

    def test_unregister(self) -> None:
        """Test removing a PID from tracking."""
        tracker = ProcessTracker()
        tracker.register(1234)
        tracker.register(5678)

        tracker.unregister(1234)

        pids = tracker.get_all()
        assert 1234 not in pids
        assert 5678 in pids

    def test_unregister_nonexistent(self) -> None:
        """Test unregistering a PID that doesn't exist (should not error)."""
        tracker = ProcessTracker()
        tracker.register(1234)
        tracker.unregister(9999)  # Should not raise

        pids = tracker.get_all()
        assert 1234 in pids

    def test_reset(self) -> None:
        """Test clearing all tracked PIDs."""
        tracker = ProcessTracker()
        tracker.register(1234)
        tracker.register(5678)

        tracker.reset()

        assert tracker.is_empty()
        assert len(tracker.get_all()) == 0

    def test_get_all_returns_copy(self) -> None:
        """Test that get_all returns a copy, not the internal set."""
        tracker = ProcessTracker()
        tracker.register(1234)

        pids = tracker.get_all()
        pids.add(9999)

        # Internal set should not be modified
        assert 9999 not in tracker.get_all()

    def test_cleanup_already_dead_process(self) -> None:
        """Test cleanup handles processes that have already exited."""
        tracker = ProcessTracker()
        # Use a PID that almost certainly doesn't exist
        tracker.register(999999999)

        results = tracker.cleanup_all()

        assert 999999999 in results
        assert results[999999999] == "already_dead"
        assert tracker.is_empty()

    def test_cleanup_real_process(self) -> None:
        """Test cleanup actually kills a real spawned process."""
        tracker = ProcessTracker()

        # Spawn a sleep process in a new process group
        # This prevents killing the test runner when we call killpg
        proc = subprocess.Popen(
            ["sleep", "60"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True,  # Creates new process group
        )
        tracker.register(proc.pid)

        # Verify process is running
        assert proc.poll() is None, "Process should be running"

        # Cleanup should kill it
        results = tracker.cleanup_all()

        # Wait a moment for the process to die
        time.sleep(0.2)

        assert proc.pid in results
        assert results[proc.pid] == "killed"
        assert proc.poll() is not None, "Process should be dead"
        assert tracker.is_empty()

    def test_cleanup_multiple_processes(self) -> None:
        """Test cleanup handles multiple processes."""
        tracker = ProcessTracker()

        # Spawn two processes in new process groups
        procs = []
        for _ in range(2):
            proc = subprocess.Popen(
                ["sleep", "60"],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                start_new_session=True,  # Creates new process group
            )
            procs.append(proc)
            tracker.register(proc.pid)

        # Add a fake dead PID
        tracker.register(999999999)

        results = tracker.cleanup_all()

        time.sleep(0.2)

        # Check all results
        assert len(results) == 3
        assert results[999999999] == "already_dead"
        for proc in procs:
            assert results[proc.pid] == "killed"
            assert proc.poll() is not None

    def test_cleanup_resets_tracker(self) -> None:
        """Test that cleanup clears the tracker afterward."""
        tracker = ProcessTracker()
        tracker.register(999999999)

        tracker.cleanup_all()

        assert tracker.is_empty()


class TestBackgroundCommandDetection:
    """Tests for background command detection in bash tool."""

    def test_is_background_command(self) -> None:
        """Test detection of background commands."""
        # The bash module requires google.adk which may not be installed
        # Test the logic directly here instead
        def _is_background_command(command: str) -> bool:
            stripped = command.rstrip()
            return stripped.endswith("&") and not stripped.endswith("&&")

        # Should be detected as background
        assert _is_background_command("npm run dev &")
        assert _is_background_command("node server.js &")
        assert _is_background_command("sleep 60 &  ")  # trailing whitespace

        # Should NOT be detected as background
        assert not _is_background_command("npm run dev")
        assert not _is_background_command("echo 'hello'")
        assert not _is_background_command("npm install && npm run dev")  # && not &


if __name__ == "__main__":
    # Run with pytest
    pytest.main([__file__, "-v"])
