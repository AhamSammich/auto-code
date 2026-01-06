"""
Base Renderer
=============

Abstract base class for output renderers.
"""

import sys
from abc import ABC, abstractmethod
from contextlib import contextmanager
from typing import TextIO

from autonomous_coding.output.events import EventType, OutputEvent


class BaseRenderer(ABC):
    """
    Abstract base class for output renderers.

    Renderers handle the display/output of normalized events.
    Each renderer can format output differently (plain text, rich UI, JSON, etc).
    """

    def __init__(self, output: TextIO = sys.stdout):
        """
        Initialize the renderer.

        Args:
            output: Output stream to write to (default: stdout)
        """
        self.output = output
        self._accumulated_text = ""

    @property
    @abstractmethod
    def name(self) -> str:
        """Renderer identifier (e.g., 'plain', 'rich', 'json')."""

    @abstractmethod
    def render(self, event: OutputEvent) -> None:
        """
        Render a single event to the output stream.

        Args:
            event: The normalized event to render
        """

    def accumulate_text(self, event: OutputEvent) -> None:
        """
        Track text for response accumulation.

        Called by render() implementations to collect text content.

        Args:
            event: The event being rendered
        """
        if event.type == EventType.TEXT_CHUNK and event.text:
            self._accumulated_text += event.text

    def get_accumulated_text(self) -> str:
        """
        Return all accumulated text content.

        Returns:
            The full text accumulated during rendering
        """
        return self._accumulated_text

    def reset(self) -> None:
        """Reset accumulated state for a new session."""
        self._accumulated_text = ""

    def start_session(self, session_num: int, session_type: str) -> None:
        """
        Called at session start.

        Override to display custom session headers.

        Args:
            session_num: Session iteration number
            session_type: Type of session (e.g., "INITIALIZER", "CODING AGENT")
        """
        pass

    def end_session(self) -> None:
        """
        Called at session end.

        Override to display custom session footers.
        """
        pass

    def show_progress(
        self,
        passing: int,
        total: int,
        blocked: int = 0,
    ) -> None:
        """
        Display progress summary.

        Override to customize progress display.

        Args:
            passing: Number of passing tests
            total: Total number of tests
            blocked: Number of blocked tests
        """
        pass

    @contextmanager
    def progress(self, description: str):
        """
        Context manager for displaying progress during long-running operations.

        Override to customize progress indicators (spinners, progress bars, etc).
        Default implementation is a no-op.

        Args:
            description: Description of the operation being performed

        Example:
            with renderer.progress("Installing dependencies"):
                install_packages()
        """
        yield
