"""
Output Events
=============

Normalized event types for provider-agnostic output handling.
"""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Optional


class EventType(Enum):
    """Categorization of output events."""

    SESSION_START = "session_start"
    SESSION_END = "session_end"
    TEXT_CHUNK = "text_chunk"
    TOOL_START = "tool_start"
    TOOL_RESULT = "tool_result"
    PROGRESS = "progress"
    ERROR = "error"
    RATE_LIMIT = "rate_limit"
    TURN_COMPLETE = "turn_complete"


@dataclass
class OutputEvent:
    """
    Normalized output event from any provider.

    This provides a common interface for all provider events,
    enabling provider-agnostic rendering and streaming.
    """

    type: EventType
    timestamp: datetime = field(default_factory=datetime.now)

    # Content fields (populated based on event type)
    text: Optional[str] = None
    tool_name: Optional[str] = None
    tool_input: Optional[dict[str, Any]] = None
    tool_output: Optional[str] = None
    is_error: bool = False
    is_blocked: bool = False

    # Progress tracking
    tests_passing: Optional[int] = None
    tests_total: Optional[int] = None
    tests_blocked: Optional[int] = None

    # Session info
    session_num: Optional[int] = None
    session_type: Optional[str] = None

    # Metadata
    provider: Optional[str] = None
    raw_event: Optional[Any] = field(default=None, repr=False)

    def to_dict(self) -> dict[str, Any]:
        """Convert to JSON-serializable dict."""
        return {
            "type": self.type.value,
            "timestamp": self.timestamp.isoformat(),
            "text": self.text,
            "tool_name": self.tool_name,
            "tool_input": self.tool_input,
            "tool_output": self.tool_output,
            "is_error": self.is_error,
            "is_blocked": self.is_blocked,
            "tests_passing": self.tests_passing,
            "tests_total": self.tests_total,
            "tests_blocked": self.tests_blocked,
            "session_num": self.session_num,
            "session_type": self.session_type,
            "provider": self.provider,
        }
