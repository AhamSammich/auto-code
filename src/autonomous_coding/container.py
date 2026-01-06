"""
Docker container management for auto-code.

Provides functions for building, running, and managing Docker containers
for isolated agent execution.
"""

import os
import shutil
import signal
import subprocess
import uuid
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class ContainerConfig:
    """Configuration for container execution."""

    worktree_path: Path
    git_root: Path
    image: str = "auto-code:latest"
    network: str = "bridge"
    env_vars: dict[str, str] = field(default_factory=dict)
    ssh_agent: bool = True

    def __post_init__(self) -> None:
        self.worktree_path = Path(self.worktree_path).resolve()
        self.git_root = Path(self.git_root).resolve()


class ContainerError(Exception):
    """Error during container operations."""

    pass


def parse_env_file(file_path: Path) -> dict[str, str]:
    """
    Parse environment variables from a file.

    Supports:
    - KEY=VALUE format (one per line)
    - Comments starting with #
    - Empty lines (ignored)
    - Quoted values (quotes are stripped)

    Args:
        file_path: Path to the env file

    Returns:
        Dictionary of environment variables

    Raises:
        ContainerError: If file cannot be read or has invalid format
    """
    env_vars: dict[str, str] = {}

    try:
        with open(file_path) as f:
            for line_num, line in enumerate(f, 1):
                line = line.strip()

                # Skip empty lines and comments
                if not line or line.startswith("#"):
                    continue

                # Parse KEY=VALUE
                if "=" not in line:
                    raise ContainerError(
                        f"Invalid format in {file_path} line {line_num}: "
                        f"expected KEY=VALUE, got: {line}"
                    )

                key, value = line.split("=", 1)
                key = key.strip()

                if not key:
                    raise ContainerError(
                        f"Empty key in {file_path} line {line_num}: {line}"
                    )

                # Strip quotes from value if present
                value = value.strip()
                if (value.startswith('"') and value.endswith('"')) or (
                    value.startswith("'") and value.endswith("'")
                ):
                    value = value[1:-1]

                env_vars[key] = value

    except FileNotFoundError:
        raise ContainerError(f"Environment file not found: {file_path}")
    except PermissionError:
        raise ContainerError(f"Permission denied reading: {file_path}")

    return env_vars


def check_docker_available() -> bool:
    """
    Check if Docker is available and running.

    Returns:
        True if Docker is available, False otherwise.
    """
    if not shutil.which("docker"):
        return False

    result = subprocess.run(
        ["docker", "info"],
        capture_output=True,
        text=True,
    )
    return result.returncode == 0


def get_dockerfile_path() -> Path:
    """Get path to the Dockerfile in the auto-code package."""
    # Try to find relative to this file
    package_dir = Path(__file__).parent.parent.parent
    dockerfile = package_dir / "docker" / "Dockerfile"

    if dockerfile.exists():
        return dockerfile

    # Check AUTO_CODE_SOURCE
    source = os.environ.get("AUTO_CODE_SOURCE")
    if source:
        dockerfile = Path(source) / "docker" / "Dockerfile"
        if dockerfile.exists():
            return dockerfile

    raise ContainerError(
        "Dockerfile not found. Ensure auto-code is installed from source or "
        "AUTO_CODE_SOURCE environment variable is set."
    )


def get_build_context() -> Path:
    """Get the build context directory (project root with pyproject.toml)."""
    package_dir = Path(__file__).parent.parent.parent

    if (package_dir / "pyproject.toml").exists():
        return package_dir

    source = os.environ.get("AUTO_CODE_SOURCE")
    if source:
        source_path = Path(source)
        if (source_path / "pyproject.toml").exists():
            return source_path

    raise ContainerError(
        "Build context not found. Ensure auto-code is installed from source or "
        "AUTO_CODE_SOURCE environment variable is set."
    )


def build_image(
    tag: str = "auto-code:latest",
    no_cache: bool = False,
    quiet: bool = False,
) -> bool:
    """
    Build the auto-code Docker image.

    Args:
        tag: Image tag (default: auto-code:latest)
        no_cache: Build without using cache
        quiet: Suppress build output

    Returns:
        True if build succeeded, False otherwise.

    Raises:
        ContainerError: If Docker is not available or Dockerfile not found.
    """
    if not check_docker_available():
        raise ContainerError(
            "Docker is not available. Please install Docker and ensure it's running."
        )

    dockerfile = get_dockerfile_path()
    context = get_build_context()

    cmd = [
        "docker",
        "build",
        "-t",
        tag,
        "-f",
        str(dockerfile),
    ]

    if no_cache:
        cmd.append("--no-cache")

    cmd.append(str(context))

    if not quiet:
        print(f"Building image {tag} from {context}...")

    result = subprocess.run(
        cmd,
        capture_output=quiet,
        text=True,
    )

    if result.returncode != 0:
        if quiet and result.stderr:
            print(result.stderr)
        return False

    if not quiet:
        print(f"Image {tag} built successfully.")

    return True


def _build_volume_mounts(config: ContainerConfig) -> list[str]:
    """Build volume mount arguments for docker run."""
    args = []

    # Worktree (read-write)
    args.extend(["-v", f"{config.worktree_path}:/home/autocode/worktree"])

    # Git root (read-only for git operations)
    args.extend(["-v", f"{config.git_root}:/home/autocode/repo:ro"])

    # SSH agent forwarding
    if config.ssh_agent:
        ssh_sock = os.environ.get("SSH_AUTH_SOCK")
        if ssh_sock and Path(ssh_sock).exists():
            args.extend(["-v", f"{ssh_sock}:/ssh-agent:ro"])

        # SSH known hosts
        known_hosts = Path.home() / ".ssh" / "known_hosts"
        if known_hosts.exists():
            args.extend(["-v", f"{known_hosts}:/home/autocode/.ssh/known_hosts:ro"])

    return args


def _build_env_args(config: ContainerConfig) -> list[str]:
    """Build environment variable arguments for docker run."""
    args = []

    # Claude API authentication
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    oauth_token = os.environ.get("CLAUDE_CODE_OAUTH_TOKEN")

    if api_key:
        args.extend(["-e", f"ANTHROPIC_API_KEY={api_key}"])
    elif oauth_token:
        args.extend(["-e", f"CLAUDE_CODE_OAUTH_TOKEN={oauth_token}"])
    else:
        raise ContainerError(
            "No Claude authentication found. Set ANTHROPIC_API_KEY or "
            "CLAUDE_CODE_OAUTH_TOKEN environment variable."
        )

    # SSH agent socket path inside container
    if config.ssh_agent and os.environ.get("SSH_AUTH_SOCK"):
        args.extend(["-e", "SSH_AUTH_SOCK=/ssh-agent"])

    # User-provided environment variables
    for key, value in config.env_vars.items():
        args.extend(["-e", f"{key}={value}"])

    return args


def run_container(
    config: ContainerConfig,
    mode: str,
    spec_file: Path,
    interactive: bool = True,
) -> int:
    """
    Run auto-code agent in a Docker container.

    Args:
        config: Container configuration
        mode: Agent mode ('build' or 'extend')
        spec_file: Path to spec file (relative to worktree)
        interactive: Run in interactive mode with TTY

    Returns:
        Exit code from the container.

    Raises:
        ContainerError: If Docker is not available or container fails to start.
    """
    if not check_docker_available():
        raise ContainerError(
            "Docker is not available. Please install Docker and ensure it's running."
        )

    container_name = f"auto-code-{uuid.uuid4().hex[:8]}"

    cmd = [
        "docker",
        "run",
        "--rm",  # Remove container when it exits
        "--name",
        container_name,
        "--network",
        config.network,
    ]

    if interactive:
        cmd.extend(["-it"])

    # Add volume mounts
    cmd.extend(_build_volume_mounts(config))

    # Add environment variables
    cmd.extend(_build_env_args(config))

    # Image and command
    cmd.append(config.image)
    cmd.extend([mode, str(spec_file)])

    # Set up signal handler for graceful shutdown
    original_sigint = signal.getsignal(signal.SIGINT)

    def handle_sigint(signum: int, frame: object) -> None:
        print("\nStopping container...")
        subprocess.run(
            ["docker", "stop", container_name],
            capture_output=True,
        )

    try:
        signal.signal(signal.SIGINT, handle_sigint)
        result = subprocess.run(cmd)
        return result.returncode

    finally:
        signal.signal(signal.SIGINT, original_sigint)
        # Ensure container is removed (in case --rm failed)
        subprocess.run(
            ["docker", "rm", "-f", container_name],
            capture_output=True,
        )


def cleanup_containers(all_stopped: bool = False) -> int:
    """
    Remove stopped auto-code containers.

    Args:
        all_stopped: If True, remove all stopped containers (not just auto-code)

    Returns:
        Number of containers removed.
    """
    if not check_docker_available():
        raise ContainerError("Docker is not available.")

    if all_stopped:
        # Remove all stopped containers
        result = subprocess.run(
            ["docker", "container", "prune", "-f"],
            capture_output=True,
            text=True,
        )
        # Parse output for count
        return 0  # docker prune doesn't return count easily

    # List auto-code containers
    result = subprocess.run(
        [
            "docker",
            "ps",
            "-a",
            "--filter",
            "name=auto-code-",
            "--filter",
            "status=exited",
            "-q",
        ],
        capture_output=True,
        text=True,
    )

    if result.returncode != 0 or not result.stdout.strip():
        return 0

    container_ids = result.stdout.strip().split("\n")

    # Remove each container
    for container_id in container_ids:
        subprocess.run(
            ["docker", "rm", container_id],
            capture_output=True,
        )

    return len(container_ids)


def image_exists(tag: str = "auto-code:latest") -> bool:
    """Check if the auto-code image exists."""
    if not check_docker_available():
        return False

    result = subprocess.run(
        ["docker", "image", "inspect", tag],
        capture_output=True,
    )
    return result.returncode == 0
