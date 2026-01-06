"""
Plain Text Renderer
===================

Renders output as plain text, matching the original output behavior.
"""

from contextlib import contextmanager
from threading import Event, Thread

from autonomous_coding.output.events import EventType, OutputEvent
from autonomous_coding.output.renderers.base import BaseRenderer


class PlainTextRenderer(BaseRenderer):
    """
    Plain text renderer matching current output behavior.

    This is the default renderer and maintains backward compatibility
    with the existing output format.
    """

    @property
    def name(self) -> str:
        return "plain"

    def render(self, event: OutputEvent) -> None:
        """Render event as plain text."""
        self.accumulate_text(event)

        if event.type == EventType.TEXT_CHUNK and event.text:
            print(event.text, end="", flush=True, file=self.output)

        elif event.type == EventType.TOOL_START:
            print(f"\n[Tool: {event.tool_name}]", flush=True, file=self.output)
            if event.tool_input:
                input_str = str(event.tool_input)
                if len(input_str) > 200:
                    input_str = input_str[:200] + "..."
                print(f"   Input: {input_str}", flush=True, file=self.output)

        elif event.type == EventType.TOOL_RESULT:
            if event.is_blocked:
                print(
                    f"   [BLOCKED] {event.tool_output}",
                    flush=True,
                    file=self.output,
                )
            elif event.is_error:
                print(
                    f"   [Error] {event.tool_output}",
                    flush=True,
                    file=self.output,
                )
            else:
                print("   [Done]", flush=True, file=self.output)

        elif event.type == EventType.TURN_COMPLETE:
            print("\n[Turn complete]", flush=True, file=self.output)

        elif event.type == EventType.ERROR:
            print(
                f"\nError: {event.text or 'Unknown error'}",
                flush=True,
                file=self.output,
            )

        elif event.type == EventType.RATE_LIMIT:
            print(
                f"\n[Rate Limited] {event.text}",
                flush=True,
                file=self.output,
            )

    def start_session(self, session_num: int, session_type: str) -> None:
        """Print session header."""
        print("\n" + "=" * 56, file=self.output)
        print(f"  SESSION {session_num}: {session_type}", file=self.output)
        print("=" * 56, file=self.output)
        print(file=self.output)

    def end_session(self) -> None:
        """Print session separator."""
        print("\n" + "-" * 70 + "\n", file=self.output)

    def show_progress(
        self,
        passing: int,
        total: int,
        blocked: int = 0,
    ) -> None:
        """Display progress summary."""
        if total > 0:
            pct = (passing / total) * 100
            msg = f"Progress: {passing}/{total} tests passing ({pct:.1f}%)"
            if blocked > 0:
                msg += f", {blocked} blocked"
            print(msg, file=self.output)

    @contextmanager
    def progress(self, description: str):
        """Display text-based progress indicator with animated dots."""
        print(f"\n{description}", end="", flush=True, file=self.output)

        # Start a background thread to animate dots
        stop_event = Event()

        def animate_dots():
            dots = 0
            while not stop_event.is_set():
                print(".", end="", flush=True, file=self.output)
                dots += 1
                if dots % 3 == 0:
                    # Backspace to remove dots and restart
                    print("\b\b\b   \b\b\b", end="", flush=True, file=self.output)
                stop_event.wait(0.5)

        thread = Thread(target=animate_dots, daemon=True)
        thread.start()

        try:
            yield
        finally:
            stop_event.set()
            thread.join(timeout=1.0)
            print(" Done", flush=True, file=self.output)
