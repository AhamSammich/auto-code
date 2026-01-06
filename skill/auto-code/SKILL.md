---
name: auto-code
description: Run an autonomous coding agent that builds applications from specifications. Use when asked to "build an app autonomously", "run autonomous agent", or "create application from spec".
allowed-tools: Bash(python*), Bash(pip*), Read, Glob
---

# Autonomous Coding Agent Skill

Build complete applications from specification files using a multi-session autonomous agent.

## Usage

Build a new application from a spec:
```
/auto-code build ./path/to/spec.txt
```

With additional options:
```
/auto-code build ./spec.txt -o ./output -n 10
```

Extend an existing project:
```
/auto-code extend ./features.txt
/auto-code extend ./features.txt -p ./my-project
```

## How It Works

This skill invokes the `auto-code` Python package to:
1. Read your application specification
2. Create a feature list with 200+ test cases
3. Implement features one by one with browser-based verification
4. Continue across sessions until all features pass

## Prerequisites

The package must be installed from source:
```bash
# Clone and install
git clone https://github.com/AhamSammich/auto-code.git
cd auto-code
pip install -e .
```

Authentication is required - set one of:
- `ANTHROPIC_API_KEY` - API key from console.anthropic.com
- `CLAUDE_CODE_OAUTH_TOKEN` - OAuth token (run `claude setup-token`)

## Invocation

When this skill is triggered, run the appropriate command:

**For greenfield (new app):**
```bash
auto-code build <spec_path> -o <output_dir>
```

**For extension (add features):**
```bash
auto-code extend <features_path> -p <project_dir>
```

Replace `<spec_path>` with the user's specification file path.
Replace `<output_dir>` with the desired output directory (default: ./autonomous_project).

## Commands

### `auto-code build`

Build a new application from a specification.

| Argument | Required | Description |
|----------|----------|-------------|
| `SPEC` | Yes | Path to the application specification file (positional) |
| `-o, --output` | No | Output directory (default: `./autonomous_project`) |
| `-n, --max-sessions` | No | Maximum agent sessions (default: unlimited) |
| `--model` | No | Model to use (default: `claude-sonnet-4-5-20250929`) |
| `--format` | No | Output format: rich, plain, json (default: rich) |

### `auto-code extend`

Add features to an existing project.

| Argument | Required | Description |
|----------|----------|-------------|
| `FEATURES` | No* | Path to features specification file |
| `-p, --project` | No | Project directory to extend (default: current directory) |
| `--app-spec` | No* | Original app spec for feature comparison |
| `-n, --max-sessions` | No | Maximum agent sessions (default: unlimited) |

*Either `FEATURES` or `--app-spec` is required.

### `auto-code install`

Install Claude Code skills.

```bash
auto-code install          # Interactive install
auto-code install --force  # Overwrite existing
```

## Security

The agent runs in a sandboxed environment with:
- Filesystem access restricted to the project directory
- Bash commands limited to a safe allowlist
- No ability to modify security settings
