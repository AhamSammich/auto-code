# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

This is a Python package (`auto-code`) that runs autonomous coding sessions using the Claude Agent SDK. It implements a multi-session agent pattern that can build complete applications from specifications or extend existing projects with new features.

## Common Commands

```bash
# Install in development mode
pip install -e .

# Install with dev dependencies
pip install -e ".[dev]"

# Run tests
pytest
python tests/test_security.py

# Lint
ruff check src/

# Type check
pyright src/

# Run the agent (greenfield mode - build new app)
auto-code --spec ./spec.txt

# Run the agent (extension mode - add features to existing project)
auto-code --extend ./features.txt

# Install Claude Code skills (auto-code, generate-spec, generate-feature-spec)
auto-code --install-skills
```

## Architecture

### Two-Mode Agent Pattern

**Greenfield Mode** (new projects):
1. Session 1 uses `initializer_prompt.md` - creates feature_list.json, init.sh, git setup
2. Sessions 2+ use `coding_prompt.md` - implements features from feature_list.json

**Extension Mode** (existing projects):
1. Session 1 uses `extension_initializer_prompt.md` - analyzes codebase, creates codebase-analysis.md and feature_list.json
2. Sessions 2+ use `extension_coding_prompt.md` - implements new features following existing patterns

### Key Modules

| Module | Purpose |
|--------|---------|
| `agent.py` | Main orchestration loop, session management, status handling |
| `cli.py` | CLI argument parsing, skill installation |
| `client.py` | Claude SDK client with multi-layered security (sandbox, permissions, hooks) |
| `security.py` | Bash command allowlist validation |
| `prompts.py` | Loads mode-specific prompts from `prompts/` directory |
| `mcp.py` | MCP server configuration loading with env var expansion |

### Security Model (Defense in Depth)

Three layers:
1. **OS-Level Sandbox** - Bash commands isolated
2. **Filesystem Permissions** - Read/write restrictions based on mode
3. **Bash Allowlist** (`security.py`) - Only approved commands (npm, node, git, etc.)

Special command restrictions:
- `chmod`: Only `+x` mode allowed
- `pkill`: Only dev processes (node, npm, npx, vite, next)
- `init.sh`: Only `./init.sh` or paths ending in `/init.sh`

### Data Flow

```
CLI → parse_args() → run_autonomous_agent() → Main loop:
  → create_client() with security settings
  → Load prompt based on session type
  → run_agent_session() with streaming
  → Check completion signal
  → Auto-continue with 3s delay
```

### State Persistence

Progress persists across sessions via:
- `feature_list.json` - Source of truth for test cases and their status
- Git commits - Code changes tracked between sessions
- `claude-progress.txt` - Session notes

## Public API

```python
from autonomous_coding import (
    run_autonomous_agent,    # Main entry point
    run_agent_session,       # Single session (lower-level)
    count_passing_tests,     # Check progress
)
```
