"""
Event Normalizer
================

Converts provider-specific events to normalized OutputEvent format.
"""

from typing import Any

from autonomous_coding.output.events import EventType, OutputEvent


def normalize_claude_event(event: Any) -> list[OutputEvent]:
    """
    Convert Claude SDK event to normalized OutputEvent(s).

    Handles:
    - AssistantMessage with TextBlock, ToolUseBlock
    - UserMessage with ToolResultBlock

    Args:
        event: Claude SDK event object

    Returns:
        List of normalized OutputEvent objects
    """
    events = []
    event_type = type(event).__name__

    if event_type == "AssistantMessage" and hasattr(event, "content"):
        for block in event.content:
            block_type = type(block).__name__

            if block_type == "TextBlock" and hasattr(block, "text"):
                events.append(
                    OutputEvent(
                        type=EventType.TEXT_CHUNK,
                        text=block.text,
                        provider="claude",
                        raw_event=block,
                    )
                )
            elif block_type == "ToolUseBlock" and hasattr(block, "name"):
                tool_input = getattr(block, "input", {})
                events.append(
                    OutputEvent(
                        type=EventType.TOOL_START,
                        tool_name=block.name,
                        tool_input=tool_input if isinstance(tool_input, dict) else {},
                        provider="claude",
                        raw_event=block,
                    )
                )

    elif event_type == "UserMessage" and hasattr(event, "content"):
        for block in event.content:
            block_type = type(block).__name__

            if block_type == "ToolResultBlock":
                result_content = getattr(block, "content", "")
                is_error = getattr(block, "is_error", False)
                is_blocked = "blocked" in str(result_content).lower()

                events.append(
                    OutputEvent(
                        type=EventType.TOOL_RESULT,
                        tool_output=str(result_content)[:500] if is_error else None,
                        is_error=is_error,
                        is_blocked=is_blocked,
                        provider="claude",
                        raw_event=block,
                    )
                )

    return events


def normalize_google_event(event: Any) -> list[OutputEvent]:
    """
    Convert Google ADK event to normalized OutputEvent(s).

    Handles:
    - Content with text parts
    - Function calls and responses
    - Turn completion indicators

    Args:
        event: Google ADK event object

    Returns:
        List of normalized OutputEvent objects
    """
    events = []

    if hasattr(event, "content") and event.content is not None:
        content = event.content
        parts = getattr(content, "parts", None) or []

        for part in parts:
            # Handle text content
            if hasattr(part, "text") and part.text:
                events.append(
                    OutputEvent(
                        type=EventType.TEXT_CHUNK,
                        text=part.text,
                        provider="google",
                        raw_event=part,
                    )
                )

            # Handle function calls (tool invocations)
            if hasattr(part, "function_call") and part.function_call:
                func_call = part.function_call
                func_name = getattr(func_call, "name", "unknown")
                func_args = getattr(func_call, "args", {})

                events.append(
                    OutputEvent(
                        type=EventType.TOOL_START,
                        tool_name=func_name,
                        tool_input=func_args if isinstance(func_args, dict) else {},
                        provider="google",
                        raw_event=part,
                    )
                )

            # Handle function responses (tool results)
            if hasattr(part, "function_response") and part.function_response:
                func_response = part.function_response
                func_name = getattr(func_response, "name", "unknown")
                response_content = getattr(func_response, "response", {})
                response_str = str(response_content)

                is_error = "error" in response_str.lower()
                is_blocked = "blocked" in response_str.lower()

                events.append(
                    OutputEvent(
                        type=EventType.TOOL_RESULT,
                        tool_name=func_name,
                        tool_output=response_str[:200] if is_error else None,
                        is_error=is_error,
                        is_blocked=is_blocked,
                        provider="google",
                        raw_event=part,
                    )
                )

    # Handle turn completion
    if hasattr(event, "turn_complete") and event.turn_complete:
        events.append(
            OutputEvent(
                type=EventType.TURN_COMPLETE,
                provider="google",
                raw_event=event,
            )
        )

    return events


def normalize_event(event: Any, provider_name: str) -> list[OutputEvent]:
    """
    Route to appropriate normalizer based on provider.

    Args:
        event: Raw provider event
        provider_name: Name of the provider ("claude" or "google")

    Returns:
        List of normalized OutputEvent objects
    """
    if provider_name == "claude":
        return normalize_claude_event(event)
    elif provider_name == "google":
        return normalize_google_event(event)
    else:
        return []
