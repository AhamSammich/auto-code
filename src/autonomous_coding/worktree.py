"""
Git worktree setup for autonomous coding sessions.

Creates an isolated worktree with dependencies installed and auto-code ready to run.
"""

import os
import shutil
import subprocess
import sys
import venv
from datetime import datetime
from pathlib import Path


def get_git_root() -> Path:
    """Get the root directory of the current git repository."""
    result = subprocess.run(
        ["git", "rev-parse", "--show-toplevel"],
        capture_output=True,
        text=True,
        check=True,
    )
    return Path(result.stdout.strip())


def get_current_branch() -> str:
    """Get the name of the current git branch."""
    result = subprocess.run(
        ["git", "rev-parse", "--abbrev-ref", "HEAD"],
        capture_output=True,
        text=True,
        check=True,
    )
    return result.stdout.strip()


def branch_exists(branch_name: str) -> bool:
    """Check if a git branch already exists."""
    result = subprocess.run(
        ["git", "rev-parse", "--verify", branch_name],
        capture_output=True,
        text=True,
    )
    return result.returncode == 0


def generate_branch_name(worktree_path: Path) -> str:
    """
    Generate a unique branch name for the worktree.

    Format: auto-code/{final-segment}-{YYYYMMDD}[-{counter}]
    """
    final_segment = worktree_path.name
    date_str = datetime.now().strftime("%Y%m%d")
    base_name = f"auto-code/{final_segment}-{date_str}"

    # Check if branch exists, add counter if needed
    if not branch_exists(base_name):
        return base_name

    counter = 2
    while branch_exists(f"{base_name}-{counter}"):
        counter += 1
    return f"{base_name}-{counter}"


def create_git_worktree(
    worktree_path: Path,
    branch_name: str,
    base_branch: str,
) -> None:
    """Create a new git worktree with a new branch."""
    subprocess.run(
        ["git", "worktree", "add", "-b", branch_name, str(worktree_path), base_branch],
        check=True,
    )


def detect_spec_file(directory: Path) -> tuple[Path, str] | None:
    """
    Detect the spec file in a directory.

    Returns:
        Tuple of (spec_path, mode) where mode is 'build' or 'extend',
        or None if no spec file found.
    """
    app_spec = directory / "app_spec.txt"
    features_spec = directory / "features_spec.txt"

    if app_spec.exists():
        return (app_spec, "build")
    elif features_spec.exists():
        return (features_spec, "extend")
    return None


def copy_includes(
    src_dir: Path,
    dest_dir: Path,
    includes: list[str],
    quiet: bool = False,
) -> None:
    """
    Copy files and directories from source to destination.

    Args:
        src_dir: Source directory (git root)
        dest_dir: Destination directory (worktree)
        includes: List of relative paths to copy
        quiet: Suppress output messages
    """
    for include in includes:
        src_path = src_dir / include
        dest_path = dest_dir / include

        if src_path.is_file():
            dest_path.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src_path, dest_path)
            if not quiet:
                print(f"  Copied file: {include}")
        elif src_path.is_dir():
            dest_path.parent.mkdir(parents=True, exist_ok=True)
            if dest_path.exists():
                shutil.rmtree(dest_path)
            shutil.copytree(src_path, dest_path)
            if not quiet:
                print(f"  Copied directory: {include}")
        else:
            if not quiet:
                print(f"  Warning: {include} not found, skipping")


def detect_package_manager(project_dir: Path) -> str | None:
    """
    Detect which package manager to use for a project.

    Returns:
        Package manager name ('pnpm', 'bun', 'npm', 'deno') or None.
    """
    if not (project_dir / "package.json").exists():
        # Check for Deno
        if (project_dir / "deno.json").exists() or (
            project_dir / "deno.jsonc"
        ).exists():
            if shutil.which("deno"):
                return "deno"
        return None

    # Check for pnpm
    if (project_dir / "pnpm-lock.yaml").exists() and shutil.which("pnpm"):
        return "pnpm"

    # Check for bun
    if (
        (project_dir / "bun.lock").exists() or (project_dir / "bun.lockb").exists()
    ) and shutil.which("bun"):
        return "bun"

    # Fall back to npm
    if shutil.which("npm"):
        return "npm"

    return None


def clear_esbuild_cache() -> None:
    """Clear esbuild caches that can cause binary/version mismatches."""
    cache_paths = [
        Path.home() / "Library" / "Caches" / "esbuild",  # macOS
        Path.home() / ".cache" / "esbuild",  # Linux
    ]
    for cache_path in cache_paths:
        if cache_path.exists():
            shutil.rmtree(cache_path, ignore_errors=True)


def install_dependencies(project_dir: Path, package_manager: str, renderer=None) -> None:
    """
    Install project dependencies using the detected package manager.

    Args:
        project_dir: Project directory
        package_manager: One of 'npm', 'pnpm', 'bun', 'deno'
        renderer: Optional output renderer for progress display
    """
    # Unset esbuild env vars to avoid conflicts
    env = os.environ.copy()
    env.pop("ESBUILD_BINARY_PATH", None)
    env.pop("npm_config_esbuild_binary_path", None)

    node_modules = project_dir / "node_modules"

    if package_manager == "deno":
        subprocess.run(["deno", "install"], cwd=project_dir, check=True, env=env)
        return

    # For npm/pnpm/bun, clean install
    if node_modules.exists():
        shutil.rmtree(node_modules)

    if package_manager == "pnpm":
        subprocess.run(["pnpm", "install"], cwd=project_dir, check=True, env=env)
    elif package_manager == "bun":
        subprocess.run(["bun", "install"], cwd=project_dir, check=True, env=env)
    elif package_manager == "npm":
        # Try npm ci first if package-lock.json exists
        if (project_dir / "package-lock.json").exists():
            result = subprocess.run(
                ["npm", "ci", "--no-audit", "--fund=false"],
                cwd=project_dir,
                env=env,
            )
            if result.returncode != 0:
                # Retry with cache clear
                clear_esbuild_cache()
                if node_modules.exists():
                    shutil.rmtree(node_modules)
                subprocess.run(
                    ["npm", "ci", "--no-audit", "--fund=false"],
                    cwd=project_dir,
                    check=True,
                    env=env,
                )
        else:
            result = subprocess.run(
                ["npm", "install", "--no-audit", "--fund=false"],
                cwd=project_dir,
                env=env,
            )
            if result.returncode != 0:
                clear_esbuild_cache()
                if node_modules.exists():
                    shutil.rmtree(node_modules)
                subprocess.run(
                    ["npm", "install", "--no-audit", "--fund=false"],
                    cwd=project_dir,
                    check=True,
                    env=env,
                )


def setup_python_venv(project_dir: Path) -> Path:
    """
    Create a Python virtual environment in the project directory.

    Returns:
        Path to the created venv directory.
    """
    venv_path = project_dir / ".venv"
    venv.create(venv_path, with_pip=True)
    return venv_path


def get_auto_code_source_path() -> Path:
    """
    Find the source directory of the running auto-code package.

    Checks in order:
    1. AUTO_CODE_SOURCE environment variable
    2. Editable install (walks up to find pyproject.toml)
    """
    import autonomous_coding

    # Check environment variable first
    env_source = os.environ.get("AUTO_CODE_SOURCE")
    if env_source:
        source_path = Path(env_source).resolve()
        if (source_path / "pyproject.toml").exists():
            return source_path
        raise RuntimeError(
            f"AUTO_CODE_SOURCE is set to '{env_source}' but no pyproject.toml found there."
        )

    # Try to find editable install
    current = Path(autonomous_coding.__file__).parent.resolve()

    # Walk up to find pyproject.toml
    while current != current.parent:  # Stop at filesystem root
        if (current / "pyproject.toml").exists():
            return current
        current = current.parent

    # Not found - provide helpful error message
    raise RuntimeError(
        "auto-code worktree requires access to source code.\n\n"
        "Options:\n"
        "  1. Install auto-code as editable: pip install -e /path/to/auto-code\n"
        "  2. Set AUTO_CODE_SOURCE environment variable: export AUTO_CODE_SOURCE=/path/to/auto-code\n"
    )


def install_auto_code_in_venv(venv_path: Path) -> None:
    """Install auto-code from source into the virtual environment."""
    source = get_auto_code_source_path()
    pip = venv_path / "bin" / "pip"

    subprocess.run(
        [str(pip), "install", f"{source}[rich]"],
        check=True,
    )


def setup_worktree(
    worktree_path: Path,
    includes: list[str] | None = None,
    spec_file: Path | None = None,
    branch_name: str | None = None,
    skip_deps: bool = False,
    skip_venv: bool = False,
    quiet: bool = False,
    renderer=None,
) -> tuple[Path, str, str]:
    """
    Set up a complete worktree environment for auto-code.

    Args:
        worktree_path: Path where worktree should be created
        includes: Additional files/dirs to copy from source repo
        spec_file: Explicit spec file path (auto-detected if None)
        branch_name: Explicit branch name (auto-generated if None)
        skip_deps: Skip dependency installation
        skip_venv: Skip venv creation and auto-code installation
        quiet: Suppress output messages

    Returns:
        Tuple of (worktree_path, branch_name, mode) where mode is 'build' or 'extend'

    Raises:
        ValueError: If validation fails
        subprocess.CalledProcessError: If git commands fail
    """
    # Resolve to absolute path
    worktree_path = worktree_path.resolve()

    # Validate worktree path
    if worktree_path.exists():
        raise ValueError(f"Path already exists: {worktree_path}")

    # Check parent is writable
    parent = worktree_path.parent
    if not parent.exists():
        parent.mkdir(parents=True)

    # Get git info
    git_root = get_git_root()
    base_branch = get_current_branch()

    # Generate or validate branch name
    if branch_name is None:
        branch_name = generate_branch_name(worktree_path)
    elif branch_exists(branch_name):
        raise ValueError(f"Branch already exists: {branch_name}")

    # Detect spec file
    if spec_file is None:
        spec_result = detect_spec_file(git_root)
        if spec_result is None:
            raise ValueError(
                "No spec file found. Expected app_spec.txt or features_spec.txt"
            )
        spec_file, mode = spec_result
        spec_relative = spec_file.relative_to(git_root)
    else:
        spec_file = spec_file.resolve()
        if not spec_file.exists():
            raise ValueError(f"Spec file not found: {spec_file}")
        # Determine mode from filename
        if "features" in spec_file.name.lower():
            mode = "extend"
        else:
            mode = "build"
        spec_relative = spec_file.relative_to(git_root)

    if not quiet:
        print("Creating git worktree...")
        print(f"  Path: {worktree_path}")
        print(f"  Branch: {branch_name}")
        print(f"  Based on: {base_branch}")

    # Create the worktree
    create_git_worktree(worktree_path, branch_name, base_branch)

    try:
        # Build list of files to copy
        files_to_copy = [str(spec_relative)]
        if includes:
            files_to_copy.extend(includes)

        # Remove duplicates while preserving order
        seen = set()
        unique_files = []
        for f in files_to_copy:
            if f not in seen:
                seen.add(f)
                unique_files.append(f)

        if not quiet:
            print("Copying files...")
        copy_includes(git_root, worktree_path, unique_files, quiet=quiet)

        # Install dependencies
        if not skip_deps:
            pkg_manager = detect_package_manager(worktree_path)
            if pkg_manager:
                if not quiet:
                    # Use progress indicator if renderer provided
                    if renderer:
                        with renderer.progress(f"Installing dependencies with {pkg_manager}..."):
                            install_dependencies(worktree_path, pkg_manager, renderer)
                    else:
                        print(f"Installing dependencies with {pkg_manager}...")
                        install_dependencies(worktree_path, pkg_manager, None)
                    print("Dependencies installed successfully")
                else:
                    install_dependencies(worktree_path, pkg_manager, renderer)

        # Set up venv and install auto-code
        if not skip_venv:
            if not quiet:
                if renderer:
                    with renderer.progress("Creating Python virtual environment..."):
                        venv_path = setup_python_venv(worktree_path)
                    with renderer.progress("Installing auto-code..."):
                        install_auto_code_in_venv(venv_path)
                    print("auto-code installed successfully")
                else:
                    print("Creating Python virtual environment...")
                    venv_path = setup_python_venv(worktree_path)
                    print("Installing auto-code...")
                    install_auto_code_in_venv(venv_path)
                    print("auto-code installed successfully")
            else:
                venv_path = setup_python_venv(worktree_path)
                install_auto_code_in_venv(venv_path)

        if not quiet:
            print()
            print(f"Setup complete! Worktree ready at: {worktree_path}")
            print(f"Branch: {branch_name}")
            print()
            print("To start coding:")
            print(f"  cd {worktree_path}")
            print("  source .venv/bin/activate")
            if mode == "build":
                print(f"  auto-code build ./{spec_relative.name}")
            else:
                print(f"  auto-code extend ./{spec_relative.name}")

        return worktree_path, branch_name, mode

    except Exception:
        # Cleanup on failure
        if worktree_path.exists():
            # Remove worktree
            subprocess.run(
                ["git", "worktree", "remove", "--force", str(worktree_path)],
                capture_output=True,
            )
        # Delete the branch if we created it
        subprocess.run(
            ["git", "branch", "-D", branch_name],
            capture_output=True,
        )
        raise


def run_agent_in_worktree(
    worktree_path: Path,
    mode: str,
    spec_file: Path,
) -> None:
    """
    Execute auto-code in the worktree by replacing the current process.

    Args:
        worktree_path: Path to the worktree
        mode: 'build' or 'extend'
        spec_file: Path to the spec file (relative to worktree)
    """
    venv_python = worktree_path / ".venv" / "bin" / "python"
    auto_code = worktree_path / ".venv" / "bin" / "auto-code"

    if not auto_code.exists():
        print(f"Error: auto-code not found at {auto_code}")
        print("Run without --run flag and install manually")
        sys.exit(1)

    # Build command
    cmd = [str(auto_code), mode, str(spec_file)]

    # Change to worktree directory and exec
    os.chdir(worktree_path)
    exec_args = [str(venv_python), "-m", "autonomous_coding.cli"] + cmd[1:]
    os.execv(str(venv_python), exec_args)
