# Autonomous Coding Agent

> **Note:** This project is a modified fork of the [autonomous-coding quickstart](https://github.com/anthropics/claude-quickstarts/tree/main/autonomous-coding) from [claude-quickstarts](https://github.com/anthropics/claude-quickstarts).

A reusable package for running long-running autonomous coding sessions with the Claude Agent SDK. This package implements a two-agent pattern (initializer + coding agent) that can build complete applications from specifications over multiple sessions.

## Installation

```bash
pip install autonomous-coding
```

Or install from source:
```bash
pip install -e .
```

## Prerequisites

**Claude Code CLI:** Install the latest version:
```bash
npm install -g @anthropic-ai/claude-code
```

**Authentication:** Set one of these environment variables:
```bash
# Option 1: API Key (from console.anthropic.com)
export ANTHROPIC_API_KEY='your-api-key-here'

# Option 2: OAuth Token (for Claude Pro/Max users)
export CLAUDE_CODE_OAUTH_TOKEN='your-oauth-token'
# (Generate with: claude setup-token)
```

## Usage

### Modes

The agent supports two modes:

| Mode | Use Case | Filesystem Access |
|------|----------|-------------------|
| `greenfield` (default) | Build a new application from scratch | Restricted to project directory |
| `extend` | Add features to an existing project | Read access to entire project |

### Command Line

```bash
# GREENFIELD MODE (default) - Build a new application
autonomous-coding --spec ./my_app_spec.txt
autonomous-coding --spec ./spec.txt --project-dir ./output --max-iterations 10

# EXTENSION MODE - Add features to existing project
autonomous-coding --spec ./new_features.txt --mode extend
autonomous-coding --spec ./features.txt --mode extend --project-dir ./my-project

# EXTENSION MODE with explicit features list
autonomous-coding --spec ./app_spec.txt --mode extend --features-spec ./features_spec.txt
```

### Python Library

```python
from autonomous_coding import run_autonomous_agent
import asyncio
from pathlib import Path

# Greenfield mode - build new app
asyncio.run(run_autonomous_agent(
    project_dir=Path("./my_project"),
    spec_path=Path("./my_app_spec.txt"),
    mode="greenfield"  # default
))

# Extension mode - add features to existing project
asyncio.run(run_autonomous_agent(
    project_dir=Path("."),  # current directory
    spec_path=Path("./new_features.txt"),
    mode="extend"
))

# Extension mode with explicit features spec
asyncio.run(run_autonomous_agent(
    project_dir=Path("."),
    spec_path=Path("./app_spec.txt"),
    mode="extend",
    features_spec_path=Path("./features_spec.txt")
))
```

### Claude Code Skill

Install the skill for use in Claude Code:
```bash
autonomous-coding --install-skill
```

Then invoke from Claude Code:
```
/autonomous-coding --spec ./my_spec.txt
```

## Command Line Options

| Option | Description | Default |
|--------|-------------|---------|
| `--spec` | Path to application specification file | (required) |
| `--mode` | `greenfield` (new app) or `extend` (existing project) | `greenfield` |
| `--project-dir` | Directory for the project | `./autonomous_project` (greenfield) or `.` (extend) |
| `--max-iterations` | Max agent iterations | `20` |
| `--model` | Claude model to use | `claude-sonnet-4-5-20250929` |
| `--features-spec` | Path to features specification file (extend mode only) | - |
| `--mcp-config` | Path to MCP configuration JSON file | - |
| `--install-skill` | Install Claude Code skill | - |

## How It Works

### Two-Agent Pattern

Both modes use a two-agent pattern:

**Greenfield Mode:**
1. **Initializer Agent (Session 1):** Creates `feature_list.json` with 200+ test cases, sets up project structure, and initializes git.
2. **Coding Agent (Sessions 2+):** Implements features one by one, marks them as passing.

**Extension Mode:**
1. **Extension Initializer (Session 1):** Analyzes existing codebase, creates `codebase-analysis.md`, then generates `feature_list.json` for new features only.
2. **Extension Coding Agent (Sessions 2+):** Implements new features following existing patterns, ensures no regressions.

### Extension Mode Details

When using `--mode extend`:

- **Codebase Analysis:** First session explores and documents the existing architecture
- **Pattern Matching:** Agent follows existing code style and conventions
- **Regression Testing:** Verifies existing features still work after changes
- **Minimal Changes:** Only modifies what's necessary for new features
- **Integration Focus:** Ensures new features work with existing functionality

### Features Specification (Extension Mode)

When using `--features-spec`, you provide an explicit list of features to implement.
This gives you precise control over what the agent builds.

**Format:** Structured markdown with `##` headers for each feature:

```markdown
## User Authentication
Add login and logout functionality with session management.
Support email/password authentication.

## Dark Mode Toggle
Allow users to switch between light and dark themes.
- Persist preference in localStorage
- Apply theme on page load

## Export to PDF
Add ability to export data to PDF format.
```

**Without --features-spec:** The agent analyzes the codebase, compares it to `app_spec.txt`,
and generates a feature list based on what's missing (up to ~20 features).

**With --features-spec:** The agent implements ONLY the features listed in the file,
one entry per `## Section`. No additional recommendations are added.

### Session Management

- Each session runs with a fresh context window
- Progress is persisted via `feature_list.json` and git commits
- The agent auto-continues between sessions (3 second delay)
- Press `Ctrl+C` to pause; run the same command to resume

### MCP Configuration

Configure additional MCP servers (like Supabase, Postgres, etc.) using `--mcp-config`:

```bash
autonomous-coding --spec ./spec.txt --mode extend --mcp-config ./mcp.json
```

**Config format** (`mcp.json`):

```json
{
  "servers": {
    "supabase": {
      "command": "npx",
      "args": ["@supabase/mcp-server"]
    },
    "postgres": {
      "command": "npx",
      "args": ["@modelcontextprotocol/server-postgres"],
      "env": {
        "DATABASE_URL": "${DATABASE_URL}"
      }
    }
  },
  "allowed_tools": [
    "mcp__supabase__list_tables",
    "mcp__supabase__apply_migration",
    "mcp__supabase__run_sql",
    "mcp__postgres__query"
  ]
}
```

**Fields:**
- `servers`: MCP server definitions (same format as Claude Code)
- `allowed_tools`: Explicit list of MCP tools to permit (required for security)

**Environment variables:** Use `${VAR}` syntax in args/env for dynamic values.

The default Puppeteer MCP is always included. Additional MCPs from your config are merged with the defaults.

## Important Timing Expectations

> **Note: This runs for a long time!**

- **First session (initialization):** Generates 200 test cases. Takes several minutes and may appear to hang - this is normal.
- **Subsequent sessions:** Each coding iteration takes **5-15 minutes** depending on complexity.
- **Full app:** Building all 200 features typically requires **many hours** across multiple sessions.

## Security Model

This package uses defense-in-depth security (see `security.py`):

1. **OS-level Sandbox:** Bash commands run in an isolated environment
2. **Filesystem Restrictions:** File operations restricted to the project directory only
3. **Bash Allowlist:** Only specific commands are permitted:
   - File inspection: `ls`, `cat`, `head`, `tail`, `wc`, `grep`
   - Node.js: `npm`, `node`
   - Version control: `git`
   - Process management: `ps`, `lsof`, `sleep`, `pkill` (dev processes only)

## Package Structure

```
autonomous-coding/
├── pyproject.toml                # Package configuration
├── src/autonomous_coding/        # Package source
│   ├── __init__.py               # Public API
│   ├── agent.py                  # Agent session logic
│   ├── cli.py                    # CLI entry point
│   ├── client.py                 # Claude SDK client configuration
│   ├── security.py               # Bash command allowlist
│   ├── progress.py               # Progress tracking utilities
│   ├── prompts.py                # Prompt loading utilities
│   └── prompts/                  # Bundled prompt templates
│       ├── initializer_prompt.md         # Greenfield mode - session 1
│       ├── coding_prompt.md              # Greenfield mode - sessions 2+
│       ├── extension_initializer_prompt.md  # Extend mode - session 1
│       └── extension_coding_prompt.md       # Extend mode - sessions 2+
├── skill/                        # Claude Code skill definition
│   └── SKILL.md
└── tests/                        # Security tests
    └── test_security.py
```

## Generated Project Structure

After running, your project directory will contain:

```
my_project/
├── feature_list.json         # Test cases (source of truth)
├── app_spec.txt              # Copied specification
├── init.sh                   # Environment setup script
├── claude-progress.txt       # Session progress notes
├── .claude_settings.json     # Security settings
└── [application files]       # Generated application code
```

## Running the Generated Application

After the agent completes (or pauses):

```bash
cd my_project

# Run the setup script created by the agent
./init.sh

# Or manually (typical for Node.js apps):
npm install
npm run dev
```

## Creating Your Own Specification

Create a text file describing your application. Include:
- Project overview and goals
- Technology stack requirements
- Database schema (if applicable)
- API endpoints
- UI/UX requirements
- Feature list

See the example specs in the claude-quickstarts repository for reference.

## Troubleshooting

**"Appears to hang on first run"**
This is normal. The initializer agent is generating 200+ detailed test cases.

**"Command blocked by security hook"**
The agent tried to run a command not in the allowlist. This is the security system working as intended.

**"No authentication found"**
Set either `ANTHROPIC_API_KEY` or `CLAUDE_CODE_OAUTH_TOKEN` in your environment.

## API Reference

### `run_autonomous_agent(project_dir, spec_path, model, max_iterations, mode, features_spec_path, mcp_config_path)`

Run the autonomous agent loop.

**Parameters:**
- `project_dir` (Path): Directory for the project
- `spec_path` (Path): Path to the application specification file
- `model` (str, optional): Claude model to use. Default: `claude-sonnet-4-5-20250929`
- `max_iterations` (int, optional): Maximum iterations. Default: `20`
- `mode` (str, optional): `"greenfield"` (new app) or `"extend"` (existing project). Default: `"greenfield"`
- `features_spec_path` (Path, optional): Path to features specification file (extend mode only). Default: `None`
- `mcp_config_path` (Path, optional): Path to MCP configuration JSON file. Default: `None`

### `run_agent_session(client, message, project_dir)`

Run a single agent session.

### `count_passing_tests(project_dir)`

Count passing and total tests in `feature_list.json`.

**Returns:** `(passing_count, total_count)`

## License

MIT
