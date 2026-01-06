"""
Rich Terminal Renderer
======================

Renders output with colors, boxes, and markdown using the rich library.
"""

import sys
from contextlib import contextmanager
from typing import TextIO

from rich.console import Console
from rich.markdown import Markdown
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.text import Text

from autonomous_coding.output.events import EventType, OutputEvent
from autonomous_coding.output.renderers.base import BaseRenderer


class RichRenderer(BaseRenderer):
    """
    Rich terminal UI renderer with colors, boxes, and markdown.

    Requires the 'rich' package to be installed.
    """

    def __init__(self, output: TextIO = sys.stdout):
        super().__init__(output)
        self.console = Console(file=output, force_terminal=True)
        self._text_buffer = ""
        self._in_text_block = False

    @property
    def name(self) -> str:
        return "rich"

    def _flush_text_buffer(self) -> None:
        """Render buffered text as markdown if there's content."""
        if self._text_buffer.strip():
            # Check if it looks like markdown (has code blocks, headers, etc)
            has_markdown = any(
                marker in self._text_buffer
                for marker in ["```", "**", "##", "- ", "* ", "`"]
            )
            if has_markdown:
                try:
                    md = Markdown(self._text_buffer)
                    self.console.print(md)
                except Exception:
                    # Fallback to plain text if markdown parsing fails
                    self.console.print(self._text_buffer, end="")
            # For non-markdown text, it's already been streamed
        self._text_buffer = ""
        self._in_text_block = False

    def render(self, event: OutputEvent) -> None:
        """Render event with rich formatting."""
        self.accumulate_text(event)

        if event.type == EventType.TEXT_CHUNK and event.text:
            # Stream text immediately for responsiveness
            self.console.print(event.text, end="", highlight=False)
            self._text_buffer += event.text
            self._in_text_block = True

        elif event.type == EventType.TOOL_START:
            # Flush any pending text
            if self._in_text_block:
                self.console.print()  # Newline after text
                self._text_buffer = ""
                self._in_text_block = False

            # Show tool invocation
            tool_text = Text(event.tool_name or "Unknown", style="bold cyan")
            self.console.print(
                Panel(
                    tool_text,
                    title="[dim]Tool[/dim]",
                    border_style="cyan",
                    expand=False,
                    padding=(0, 1),
                )
            )

            if event.tool_input:
                input_str = str(event.tool_input)
                if len(input_str) > 200:
                    input_str = input_str[:200] + "..."
                self.console.print(f"  [dim]{input_str}[/dim]")

        elif event.type == EventType.TOOL_RESULT:
            output = event.tool_output or ""
            if event.is_blocked:
                self.console.print(f"  [bold red]BLOCKED[/bold red] {output}")
            elif event.is_error:
                self.console.print(f"  [bold red]Error[/bold red] {output}")
            else:
                self.console.print("  [bold green]Done[/bold green]")

        elif event.type == EventType.TURN_COMPLETE:
            self._flush_text_buffer()
            self.console.print("\n[dim]Turn complete[/dim]")

        elif event.type == EventType.ERROR:
            self.console.print(
                Panel(
                    event.text or "Unknown error",
                    title="[bold red]Error[/bold red]",
                    border_style="red",
                )
            )

        elif event.type == EventType.RATE_LIMIT:
            self.console.print(
                f"\n[bold yellow]Rate Limited[/bold yellow] {event.text or ''}"
            )

        elif event.type == EventType.PROGRESS:
            if event.tests_total and event.tests_total > 0:
                passing = event.tests_passing or 0
                pct = (passing / event.tests_total) * 100
                msg = f"\n[bold]Progress:[/bold] {passing}/{event.tests_total}"
                msg += f" ({pct:.1f}%)"
                if event.tests_blocked and event.tests_blocked > 0:
                    msg += f", [yellow]{event.tests_blocked} blocked[/yellow]"
                self.console.print(msg)

    def start_session(self, session_num: int, session_type: str) -> None:
        """Display session header with rule."""
        self.console.print()
        self.console.rule(
            f"[bold blue]SESSION {session_num}: {session_type}[/bold blue]",
            style="blue",
        )
        self.console.print()

    def end_session(self) -> None:
        """Display session separator."""
        self._flush_text_buffer()
        self.console.rule(style="dim")

    def show_progress(
        self,
        passing: int,
        total: int,
        blocked: int = 0,
    ) -> None:
        """Display progress summary with color."""
        if total > 0:
            pct = (passing / total) * 100
            color = "green" if pct >= 80 else "yellow" if pct >= 50 else "red"
            msg = f"[bold]Progress:[/bold] [{color}]{passing}/{total}[/{color}]"
            msg += f" ({pct:.1f}%)"
            if blocked > 0:
                msg += f", [yellow]{blocked} blocked[/yellow]"
            self.console.print(msg)

    @contextmanager
    def progress(self, description: str):
        """Display animated progress spinner during long-running operations."""
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=self.console,
            transient=True,
        ) as progress:
            task = progress.add_task(description, total=None)
            yield
            progress.update(task, completed=True)
