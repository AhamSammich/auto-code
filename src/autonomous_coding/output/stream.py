"""
Output Event Stream
===================

Async iterator wrapper for programmatic access to agent output.
"""

from typing import AsyncIterator, Callable, Optional

from autonomous_coding.output.events import OutputEvent
from autonomous_coding.output.normalizer import normalize_event
from autonomous_coding.providers.base import BaseProvider


class OutputEventStream:
    """
    Async stream wrapper that yields normalized OutputEvents.

    Use this for programmatic access to agent output without
    going through renderers.

    Example:
        from autonomous_coding import OutputEventStream
        from autonomous_coding.output.events import EventType

        stream = OutputEventStream(provider)
        async for event in stream.run("Build a todo app"):
            if event.type == EventType.TEXT_CHUNK:
                process_text(event.text)
            elif event.type == EventType.TOOL_START:
                log_tool_use(event.tool_name)
    """

    def __init__(
        self,
        provider: BaseProvider,
        event_filter: Optional[Callable[[OutputEvent], bool]] = None,
    ):
        """
        Initialize the event stream.

        Args:
            provider: The LLM provider to stream from
            event_filter: Optional filter function to include/exclude events.
                         Return True to include event, False to skip.
        """
        self.provider = provider
        self.event_filter = event_filter
        self._accumulated_text = ""

    async def run(self, prompt: str) -> AsyncIterator[OutputEvent]:
        """
        Execute prompt and yield normalized events.

        Args:
            prompt: The user prompt to send to the provider

        Yields:
            OutputEvent instances as they arrive from the provider
        """
        self._accumulated_text = ""

        # pyright doesn't properly infer async generator return types
        async for raw_event in self.provider.run(prompt):  # type: ignore[misc]
            events = normalize_event(raw_event, self.provider.name)

            for event in events:
                # Accumulate text for later retrieval
                if event.text:
                    self._accumulated_text += event.text

                # Apply filter if provided
                if self.event_filter is None or self.event_filter(event):
                    yield event

    def get_accumulated_text(self) -> str:
        """
        Get all text accumulated during the last run.

        Returns:
            Full text content from TEXT_CHUNK events
        """
        return self._accumulated_text

    @staticmethod
    def text_only_filter(event: OutputEvent) -> bool:
        """
        Filter that only passes text chunk events.

        Use with event_filter parameter to get only text output.
        """
        from autonomous_coding.output.events import EventType

        return event.type == EventType.TEXT_CHUNK

    @staticmethod
    def tools_only_filter(event: OutputEvent) -> bool:
        """
        Filter that only passes tool-related events.

        Use with event_filter parameter to get only tool activity.
        """
        from autonomous_coding.output.events import EventType

        return event.type in (EventType.TOOL_START, EventType.TOOL_RESULT)
