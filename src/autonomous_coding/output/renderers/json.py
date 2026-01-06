"""
JSON Renderer
=============

Renders output as newline-delimited JSON for machine consumption.
"""

import json
from contextlib import contextmanager
from typing import Any

from autonomous_coding.output.events import OutputEvent
from autonomous_coding.output.renderers.base import BaseRenderer


class JsonRenderer(BaseRenderer):
    """
    JSON lines renderer for machine consumption.

    Outputs each event as a single JSON line (newline-delimited JSON format).
    This is useful for piping to other tools or programmatic processing.
    """

    @property
    def name(self) -> str:
        return "json"

    def _write_json(self, data: dict[str, Any]) -> None:
        """Write a JSON object as a single line."""
        print(json.dumps(data, default=str), file=self.output, flush=True)

    def render(self, event: OutputEvent) -> None:
        """Render event as JSON line."""
        self.accumulate_text(event)
        self._write_json(event.to_dict())

    def start_session(self, session_num: int, session_type: str) -> None:
        """Emit session start event."""
        self._write_json(
            {
                "type": "session_start",
                "session_num": session_num,
                "session_type": session_type,
            }
        )

    def end_session(self) -> None:
        """Emit session end event."""
        self._write_json({"type": "session_end"})

    def show_progress(
        self,
        passing: int,
        total: int,
        blocked: int = 0,
    ) -> None:
        """Emit progress event."""
        self._write_json(
            {
                "type": "progress",
                "tests_passing": passing,
                "tests_total": total,
                "tests_blocked": blocked,
                "percentage": (passing / total * 100) if total > 0 else 0,
            }
        )

    @contextmanager
    def progress(self, description: str):
        """
        No-op progress indicator for JSON output.

        JSON renderer should not output progress indicators as they would
        pollute the machine-readable JSON stream.
        """
        yield
