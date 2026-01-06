"""
Output Renderers
================

Registry and factory for output renderers.
"""

from typing import Optional, TextIO, Type

from autonomous_coding.output.renderers.base import BaseRenderer
from autonomous_coding.output.renderers.plain import PlainTextRenderer

# Registry of available renderers
_RENDERERS: dict[str, Type[BaseRenderer]] = {
    "plain": PlainTextRenderer,
}

# Lazy-load optional renderers
_OPTIONAL_LOADED = False


def _load_optional_renderers() -> None:
    """Load optional renderers that have dependencies."""
    global _OPTIONAL_LOADED
    if _OPTIONAL_LOADED:
        return
    _OPTIONAL_LOADED = True

    # Rich renderer (requires rich package)
    try:
        from autonomous_coding.output.renderers.rich import RichRenderer

        _RENDERERS["rich"] = RichRenderer
    except ImportError:
        pass

    # JSON renderer (no external deps)
    try:
        from autonomous_coding.output.renderers.json import JsonRenderer

        _RENDERERS["json"] = JsonRenderer
    except ImportError:
        pass


def get_available_renderers() -> list[str]:
    """
    Get list of available renderer names.

    Returns:
        List of renderer names that can be used
    """
    _load_optional_renderers()
    return list(_RENDERERS.keys())


AVAILABLE_RENDERERS = get_available_renderers()
# Prefer rich output if available, fall back to plain
DEFAULT_RENDERER = "rich" if "rich" in AVAILABLE_RENDERERS else "plain"


def get_renderer(
    name: str = DEFAULT_RENDERER,
    output: Optional[TextIO] = None,
) -> BaseRenderer:
    """
    Get a renderer instance by name.

    Args:
        name: Renderer name ("plain", "rich", "json")
        output: Optional output stream (default: stdout)

    Returns:
        Configured renderer instance

    Raises:
        ValueError: If renderer name is unknown
    """
    _load_optional_renderers()

    if name not in _RENDERERS:
        available = ", ".join(_RENDERERS.keys())
        raise ValueError(f"Unknown renderer: {name}. Available: {available}")

    if output is not None:
        return _RENDERERS[name](output)
    return _RENDERERS[name]()


__all__ = [
    "BaseRenderer",
    "PlainTextRenderer",
    "get_renderer",
    "get_available_renderers",
    "AVAILABLE_RENDERERS",
    "DEFAULT_RENDERER",
]
