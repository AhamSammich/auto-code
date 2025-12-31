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
"""

from autonomous_coding.agent import run_autonomous_agent, run_agent_session
from autonomous_coding.progress import count_passing_tests

__version__ = "0.1.0"

__all__ = [
    "run_autonomous_agent",
    "run_agent_session",
    "count_passing_tests",
    "__version__",
]
