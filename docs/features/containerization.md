# Docker Containerization

This document describes the Docker containerization feature for running auto-code agent sessions in isolated containers.

## Overview

The container feature provides two main benefits:

1. **Stronger Isolation**: Full container isolation beyond the existing OS-level sandbox
2. **Remote Execution**: Run agent sessions on remote Docker hosts

## Architecture

### Container Lifecycle

Containers are **ephemeral** by design:
- Container is created when agent session starts
- Worktree directory is mounted from host (persists changes)
- Container is automatically removed when session completes
- Code changes survive in the host worktree

### Volume Mounts

| Host Path | Container Path | Mode | Purpose |
|-----------|----------------|------|---------|
| Worktree directory | `/home/autocode/worktree` | rw | Agent workspace (persists) |
| Git repository root | `/home/autocode/repo` | ro | Git operations |
| SSH agent socket | `/ssh-agent` | ro | Git authentication |
| `~/.ssh/known_hosts` | `~/.ssh/known_hosts` | ro | SSH host verification |

### Security Model

The container adds an additional layer to the existing defense-in-depth:

1. **Container Isolation**: Full filesystem/network isolation via Docker
2. **Non-root User**: Container runs as `autocode` user (UID 1000)
3. **Read-only Mounts**: Git root mounted read-only to prevent corruption
4. **Automatic Cleanup**: `--rm` flag ensures containers are removed on exit

## Base Image

The `auto-code:latest` image (`docker/Dockerfile`) includes:

- **Python 3.12** (slim-bookworm base)
- **Node.js 20 LTS** with npm
- **pnpm 9** and **Bun** package managers
- **Git** and **ripgrep** for code operations
- **build-essential** for native dependencies
- **auto-code** pre-installed from source

## CLI Commands

### Build the Image

```bash
# Build with default tag
auto-code container build

# Build with custom tag
auto-code container build --tag auto-code:dev

# Build without cache
auto-code container build --no-cache
```

### Run Agent in Container

```bash
# Basic usage (auto-detects spec file)
auto-code container run ./my-worktree

# With custom image
auto-code container run ./my-worktree --image auto-code:dev

# With additional environment variables
auto-code container run ./my-worktree --env DEBUG=1 --env LOG_LEVEL=debug

# With environment file
auto-code container run ./my-worktree --env-file .env.local

# Multiple env files (later files override earlier ones)
auto-code container run ./my-worktree --env-file .env --env-file .env.local

# Combine env file and individual vars (--env overrides file values)
auto-code container run ./my-worktree --env-file .env --env DEBUG=1

# With custom network mode
auto-code container run ./my-worktree --network host
```

### Environment File Format

Environment files use standard `.env` format:

```bash
# Comments are supported
DATABASE_URL=postgres://localhost/mydb
API_KEY=secret123

# Quoted values (quotes are stripped)
MESSAGE="Hello World"
PATH_VAR='/usr/local/bin'

# Empty lines are ignored
DEBUG=true
```

### Cleanup Containers

```bash
# Remove stopped auto-code containers
auto-code container cleanup

# Remove all stopped containers
auto-code container cleanup --all
```

## Typical Workflow

```bash
# 1. Build the image (do once)
auto-code container build

# 2. Create a worktree (existing workflow)
auto-code worktree ../my-feature

# 3. Run agent in container
auto-code container run ../my-feature

# 4. Changes persist in worktree after container exits
cd ../my-feature
git status  # See agent's changes
```

## Environment Variables

The container automatically receives:

| Variable | Source | Required |
|----------|--------|----------|
| `ANTHROPIC_API_KEY` | Host environment | Yes (or OAuth token) |
| `CLAUDE_CODE_OAUTH_TOKEN` | Host environment | Yes (or API key) |
| `SSH_AUTH_SOCK` | Mounted socket | For git SSH auth |
| `AUTO_CODE_SOURCE` | Set in container | Pre-configured |

Additional variables can be passed via `--env KEY=VALUE`.

## Implementation Details

### Key Files

| File | Purpose |
|------|---------|
| `docker/Dockerfile` | Base image definition |
| `docker/.dockerignore` | Build context exclusions |
| `src/autonomous_coding/container.py` | Container orchestration logic |
| `src/autonomous_coding/cli.py` | CLI commands (`container` subcommand) |

### Container Module (`container.py`)

- `ContainerConfig`: Dataclass for container configuration
- `check_docker_available()`: Verify Docker is installed and running
- `build_image()`: Build the auto-code Docker image
- `run_container()`: Execute agent with proper mounts and cleanup
- `cleanup_containers()`: Remove stopped containers
- `image_exists()`: Check if image is built

## Limitations

1. **Docker Required**: Docker must be installed and the daemon running
2. **Image Size**: Base image is ~1GB due to Node.js and Python
3. **Build Time**: Initial image build takes several minutes
4. **macOS SSH Agent**: SSH agent forwarding requires Docker Desktop settings

## Future Enhancements

### Phase 2: Worktree Integration
- Add `--container` flag to `worktree` command
- Automatically skip host venv when using container
- Seamless integration: `auto-code worktree ../exp --run --container`

### Phase 3: Remote Execution
- Add `--remote HOST` flag for remote Docker hosts
- rsync-based file synchronization
- Support for `DOCKER_HOST` and SSH tunneling
