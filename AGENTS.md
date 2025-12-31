# AGENTS.md

Guidelines for agentic coding agents working in the `auto-code` repository.

## Project Overview

Python package (`auto-code`) that runs autonomous coding sessions using the Claude Agent SDK. Implements a multi-session agent pattern that builds complete applications from specifications or extends existing projects with new features.

**Tech Stack:** Python 3.10+, Claude Agent SDK, asyncio

## Build & Development Commands

### Installation

```bash
# Install in development mode
pip install -e .

# Install with dev dependencies
pip install -e ".[dev]"
```

### Testing

```bash
# Run all tests
pytest

# Run specific test file
pytest tests/test_security.py

# Run single test function
pytest tests/test_security.py::test_extract_commands

# Run tests with verbose output
pytest -v

# Run with asyncio debug mode
pytest -v --log-cli-level=DEBUG
```

### Linting & Type Checking

```bash
# Lint with ruff
ruff check src/

# Fix auto-fixable issues
ruff check --fix src/

# Type check with pyright
pyright src/
```

### Running the Agent

```bash
# Greenfield mode (build new app)
auto-code --spec ./spec.txt

# Extension mode (add features to existing project)
auto-code --extend ./features.txt
auto-code --extend --spec ./app.txt

# With options
auto-code --spec ./spec.txt --project-dir ./output --max-iterations 10

# Install Claude Code skills
auto-code --install-skills
```

## Code Style Guidelines

### Imports

- **Standard library first**, then third-party, then local imports
- Use **absolute imports** from the package root: `from autonomous_coding.security import ...`
- Alphabetize within groups
- One import per line for `from` imports

Example:
```python
import asyncio
import os
from pathlib import Path
from typing import Optional

from claude_agent_sdk import ClaudeSDKClient

from autonomous_coding.client import create_client
from autonomous_coding.progress import print_session_header
```

### Formatting

- **Line length:** 88 characters (Black/Ruff default)
- **Indentation:** 4 spaces (no tabs)
- **Strings:** Double quotes `"` preferred
- **Trailing commas:** Use in multi-line collections
- **Blank lines:** 2 between top-level functions/classes, 1 within functions

### Docstrings

Use **Google-style docstrings** with triple double-quotes:

```python
def run_agent_session(
    client: ClaudeSDKClient,
    message: str,
    project_dir: Path,
) -> tuple[str, str]:
    """
    Run a single agent session using Claude Agent SDK.

    Args:
        client: Claude SDK client
        message: The prompt to send
        project_dir: Project directory path

    Returns:
        (status, response_text) where status is:
        - "continue" if agent should continue working
        - "complete" if all features are done
        - "error" if an error occurred
    """
```

Module-level docstrings should describe the module's purpose:

```python
"""
Agent Session Logic
===================

Core agent interaction functions for running autonomous coding sessions.
"""
```

### Type Hints

- **Always use type hints** for function parameters and return values
- Use `typing` module for generics: `Optional[Path]`, `tuple[str, str]`, `list[str]`
- Use `| None` syntax (Python 3.10+) or `Optional[]` for nullable types
- Use `Path` from `pathlib` for file paths, not `str`

Example:
```python
async def run_autonomous_agent(
    project_dir: Path,
    spec_path: Optional[Path] = None,
    model: str = "claude-sonnet-4-5-20250929",
    max_iterations: Optional[int] = None,
    mode: str = "greenfield",
) -> None:
```

### Naming Conventions

- **Functions/variables:** `snake_case`
- **Classes:** `PascalCase`
- **Constants:** `UPPER_SNAKE_CASE`
- **Private functions:** `_leading_underscore`
- **Module-level constants:** Define at top after imports

Examples:
```python
DEFAULT_MODEL = "claude-sonnet-4-5-20250929"
AUTO_CONTINUE_DELAY_SECONDS = 3
COMPLETION_SIGNAL = "===== DEVELOPMENT COMPLETE ====="
```

### Error Handling

- Use **specific exceptions** when possible
- Provide **helpful error messages** with context
- Log errors before raising when appropriate
- Use `try/except` for expected failures, validate inputs before operations

Example:
```python
if mode == "extend":
    if not project_dir.exists():
        raise ValueError(f"Project directory does not exist: {project_dir}")
```

For CLI validation:
```python
if args.spec is None:
    print("Error: --spec is required")
    print("Usage: auto-code --spec ./path/to/spec.txt")
    sys.exit(1)
```

### Async Patterns

- Use `async def` for async functions
- Always `await` async calls
- Use `asyncio.run()` for top-level entry points
- Use `async with` for resource management

Example:
```python
async with client:
    status, response = await run_agent_session(client, prompt, project_dir)
```

## Security Guidelines

This project implements **defense-in-depth security** for autonomous agents:

1. **OS-Level Sandbox** - Bash commands run in isolated environment
2. **Filesystem Restrictions** - Read/write limited to project directory
3. **Bash Allowlist** (`security.py`) - Only approved commands permitted

### Security Rules

- **NEVER** add commands to `ALLOWED_COMMANDS` without thorough review
- **ALWAYS** use `shlex.split()` for command parsing (prevents injection)
- **VALIDATE** sensitive commands with dedicated validators (pkill, chmod, init.sh)
- **FAIL-SAFE** - Block commands that can't be parsed

Example of proper validation:
```python
try:
    tokens = shlex.split(command_string)
except ValueError:
    # Could not parse - fail safe by blocking
    return False, "Could not parse command for security validation"
```

## Project Structure

```
auto-code/
├── src/autonomous_coding/    # Main package
│   ├── __init__.py           # Public API exports
│   ├── agent.py              # Agent orchestration & main loop
│   ├── cli.py                # CLI argument parsing
│   ├── client.py             # Claude SDK client config
│   ├── security.py           # Bash command allowlist
│   ├── progress.py           # Progress tracking utilities
│   ├── prompts.py            # Prompt loading from prompts/
│   ├── mcp.py                # MCP server configuration
│   └── prompts/              # Bundled prompt templates
├── skill/                    # Claude Code skill definitions
├── tests/                    # Tests (pytest)
└── pyproject.toml            # Package config (hatch)
```

## Testing Guidelines

- Place tests in `tests/` directory
- Name test files `test_*.py`
- Name test functions `test_*`
- Use descriptive test names: `test_validate_chmod_only_allows_plus_x`
- Include both positive and negative test cases
- Use `pytest.mark.asyncio` for async tests

Example test structure:
```python
def test_hook(command: str, should_block: bool) -> bool:
    """Test a single command against the security hook."""
    input_data = {"tool_name": "Bash", "tool_input": {"command": command}}
    result = asyncio.run(bash_security_hook(input_data))
    was_blocked = result.get("decision") == "block"
    return was_blocked == should_block
```

## Git Commit Guidelines

Follow **Conventional Commits** format:
- `feat(scope): add feature description`
- `fix(scope): fix bug description`
- `docs: update documentation`
- `test: add or update tests`
- `refactor: code changes without changing behavior`

Examples:
```
feat(security): add chmod validation for +x mode only
fix(cli): validate mcp-config file exists before running
docs: add AGENTS.md for agentic coding guidelines
test(security): add test cases for init.sh validation
```

**ALWAYS** sign commits with `-S` flag if signing key is configured in git config.

## Common Tasks

### Adding a New Command to Allowlist

1. Add to `ALLOWED_COMMANDS` in `src/autonomous_coding/security.py`
2. If command needs validation, add to `COMMANDS_NEEDING_EXTRA_VALIDATION`
3. Create validator function: `validate_<command>_command(command_string: str) -> tuple[bool, str]`
4. Add validation in `bash_security_hook()`
5. Add test cases in `tests/test_security.py`

### Adding a New CLI Option

1. Add argument in `cli.py::parse_args()`
2. Handle in `cli.py::main()`
3. Pass to `run_autonomous_agent()` in `agent.py`
4. Update help text and README examples

### Adding a New Prompt Template

1. Create `src/autonomous_coding/prompts/<name>_prompt.md`
2. Update `prompts.py` with loader function if needed
3. Include prompt in package via `pyproject.toml` includes

## Notes

- This package uses **hatchling** as build backend
- The CLI entry point is `auto-code` → `autonomous_coding.cli:main`
- First session can take 10-20 minutes (generates 200+ test cases)
- Agent auto-continues between sessions with 3-second delay
- Press Ctrl+C to pause; rerun same command to resume
