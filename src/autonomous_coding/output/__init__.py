"""
Output System
=============

Provider-agnostic output handling with normalized events and pluggable renderers.

This module provides:
- OutputEvent: Normalized event type for all providers
- EventType: Enum of event categories
- Renderers: Plain text, rich terminal, JSON output
- OutputEventStream: Async iterator for programmatic access

Example (using a renderer):
    from autonomous_coding.output import get_renderer

    renderer = get_renderer("rich")  # or "plain", "json"
    renderer.start_session(1, "CODING AGENT")

    for event in events:
        renderer.render(event)

    renderer.end_session()

Example (programmatic streaming):
    from autonomous_coding.output import OutputEventStream, EventType

    stream = OutputEventStream(provider)
    async for event in stream.run(prompt):
        if event.type == EventType.TEXT_CHUNK:
            print(event.text, end="")
"""

from autonomous_coding.output.events import EventType, OutputEvent
from autonomous_coding.output.normalizer import normalize_event
from autonomous_coding.output.renderers import (
    AVAILABLE_RENDERERS,
    DEFAULT_RENDERER,
    BaseRenderer,
    PlainTextRenderer,
    get_available_renderers,
    get_renderer,
)
from autonomous_coding.output.stream import OutputEventStream

__all__ = [
    # Events
    "EventType",
    "OutputEvent",
    # Normalizer
    "normalize_event",
    # Stream
    "OutputEventStream",
    # Renderers
    "BaseRenderer",
    "PlainTextRenderer",
    "get_renderer",
    "get_available_renderers",
    "AVAILABLE_RENDERERS",
    "DEFAULT_RENDERER",
]
