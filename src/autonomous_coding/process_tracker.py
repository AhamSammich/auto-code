"""
Process Tracker
================

Tracks PIDs of background processes spawned during agent sessions.
Enables targeted cleanup of only processes we started, not system-wide kills.
"""

import os
import signal
import time
from typing import Literal

# Result types for cleanup operations
CleanupResult = Literal["killed", "already_dead", "permission_denied", "error"]


class ProcessTracker:
    """
    Track PIDs spawned during an agent session.

    Provides registration and cleanup of background processes,
    ensuring we only kill processes we started.

    Example:
        tracker = ProcessTracker()
        tracker.register(12345)
        tracker.register(12346)

        # At cleanup time
        results = tracker.cleanup_all()
        # {'12345': 'killed', '12346': 'already_dead'}
    """

    def __init__(self) -> None:
        """Initialize an empty tracker."""
        self._pids: set[int] = set()

    def register(self, pid: int) -> None:
        """
        Register a PID for tracking.

        Args:
            pid: Process ID to track
        """
        self._pids.add(pid)

    def unregister(self, pid: int) -> None:
        """
        Remove a PID from tracking.

        Use when a process exits normally and no cleanup is needed.

        Args:
            pid: Process ID to stop tracking
        """
        self._pids.discard(pid)

    def get_all(self) -> set[int]:
        """
        Get all tracked PIDs.

        Returns:
            Copy of the set of tracked PIDs
        """
        return self._pids.copy()

    def is_empty(self) -> bool:
        """
        Check if any PIDs are being tracked.

        Returns:
            True if no PIDs are tracked
        """
        return len(self._pids) == 0

    def reset(self) -> None:
        """Clear all tracked PIDs."""
        self._pids.clear()

    def cleanup_all(self) -> dict[int, CleanupResult]:
        """
        Kill all tracked processes and their process groups.

        Attempts to terminate each process gracefully with SIGTERM,
        then forces with SIGKILL if still alive after a brief wait.

        Returns:
            Dict mapping PID to result:
            - 'killed': Process was terminated
            - 'already_dead': Process had already exited
            - 'permission_denied': Cannot kill (not our process)
            - 'error': Other error occurred
        """
        results: dict[int, CleanupResult] = {}

        for pid in self._pids:
            results[pid] = self._kill_process(pid)

        self.reset()
        return results

    def _kill_process(self, pid: int) -> CleanupResult:
        """
        Kill a single process and its process group.

        Args:
            pid: Process ID to kill

        Returns:
            Result of the kill attempt
        """
        try:
            # First try to kill the process group
            try:
                pgid = os.getpgid(pid)
                os.killpg(pgid, signal.SIGTERM)
            except (ProcessLookupError, PermissionError):
                # Process group kill failed, try direct kill
                os.kill(pid, signal.SIGTERM)

            # Brief wait for graceful shutdown
            time.sleep(0.1)

            # Check if still alive and force kill
            try:
                os.kill(pid, 0)  # Check if process exists
                # Still alive, force kill
                try:
                    pgid = os.getpgid(pid)
                    os.killpg(pgid, signal.SIGKILL)
                except (ProcessLookupError, PermissionError):
                    os.kill(pid, signal.SIGKILL)
            except ProcessLookupError:
                pass  # Already dead from SIGTERM

            return "killed"

        except ProcessLookupError:
            return "already_dead"
        except PermissionError:
            return "permission_denied"
        except OSError:
            return "error"
