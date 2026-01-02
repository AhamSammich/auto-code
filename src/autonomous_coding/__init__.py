"""
Autonomous Coding Agent
=======================

A library for running autonomous coding sessions with Claude.

Example (greenfield - build new app):
    from autonomous_coding import run_autonomous_agent
    import asyncio
    from pathlib import Path

    asyncio.run(run_autonomous_agent(
        project_dir=Path("./my_project"),
        spec_path=Path("./my_spec.txt"),
        mode="greenfield"  # default
    ))

Example (extend - add features to existing project):
    asyncio.run(run_autonomous_agent(
        project_dir=Path("."),  # current directory
        spec_path=Path("./new_features.txt"),
        mode="extend"
    ))

Example (custom output format):
    from autonomous_coding import run_autonomous_agent, get_renderer

    renderer = get_renderer("rich")  # or "plain", "json"
    asyncio.run(run_autonomous_agent(
        project_dir=Path("./my_project"),
        spec_path=Path("./my_spec.txt"),
        renderer=renderer,
    ))

Example (programmatic streaming):
    from autonomous_coding import OutputEventStream, EventType

    stream = OutputEventStream(provider)
    async for event in stream.run(prompt):
        if event.type == EventType.TEXT_CHUNK:
            print(event.text, end="")
"""

from autonomous_coding.agent import run_agent_session, run_autonomous_agent
from autonomous_coding.output import (
    AVAILABLE_RENDERERS,
    EventType,
    OutputEvent,
    OutputEventStream,
    get_available_renderers,
    get_renderer,
)
from autonomous_coding.progress import count_passing_tests

__version__ = "0.1.0"

__all__ = [
    # Core functions
    "run_autonomous_agent",
    "run_agent_session",
    "count_passing_tests",
    # Output system
    "EventType",
    "OutputEvent",
    "OutputEventStream",
    "get_renderer",
    "get_available_renderers",
    "AVAILABLE_RENDERERS",
    # Version
    "__version__",
]
