"""
Command-line interface for auto-code.
"""

import argparse
import asyncio
import os
import shutil
import subprocess
import sys
from pathlib import Path

from autonomous_coding.agent import run_autonomous_agent
from autonomous_coding.init import load_config, run_init
from autonomous_coding.output import get_available_renderers, get_renderer
from autonomous_coding.providers import (
    AVAILABLE_PROVIDERS,
    get_default_model,
    get_default_provider_name,
)


def _add_common_arguments(parser: argparse.ArgumentParser) -> None:
    """Add arguments common to build and extend commands."""
    parser.add_argument(
        "-n",
        "--max-sessions",
        type=int,
        default=None,
        metavar="N",
        help="Maximum number of agent sessions (default: unlimited)",
    )
    parser.add_argument(
        "--provider",
        type=str,
        choices=AVAILABLE_PROVIDERS,
        default=None,
        help="LLM provider to use (default: claude)",
    )
    parser.add_argument(
        "--model",
        type=str,
        default=None,
        help="Model to use (default: provider's default model)",
    )
    parser.add_argument(
        "--mcp-config",
        type=Path,
        default=None,
        metavar="FILE",
        help="Path to MCP configuration JSON file",
    )
    parser.add_argument(
        "--format",
        type=str,
        choices=get_available_renderers(),
        default=os.environ.get("AUTO_CODE_OUTPUT_FORMAT", "rich"),
        help="Output format: rich (default), plain, json",
    )
    parser.add_argument(
        "--no-cleanup",
        action="store_true",
        default=os.environ.get("AUTO_CODE_NO_CLEANUP", "").lower() == "true",
        help="Keep session files after completion",
    )
    parser.add_argument(
        "--debug-log",
        action="store_true",
        help="Save agent output to log file for debugging",
    )


def _add_build_arguments(parser: argparse.ArgumentParser) -> None:
    """Add arguments specific to the build command."""
    parser.add_argument(
        "spec",
        type=Path,
        metavar="SPEC",
        help="Path to the application specification file",
    )
    parser.add_argument(
        "-o",
        "--output",
        type=Path,
        default=Path("./autonomous_project"),
        metavar="DIR",
        help="Output directory for the project (default: ./autonomous_project)",
    )
    _add_common_arguments(parser)


def _add_extend_arguments(parser: argparse.ArgumentParser) -> None:
    """Add arguments specific to the extend command."""
    parser.add_argument(
        "features",
        type=Path,
        nargs="?",
        default=None,
        metavar="FEATURES",
        help="Path to features specification file",
    )
    parser.add_argument(
        "-p",
        "--project",
        type=Path,
        default=Path.cwd(),
        metavar="DIR",
        help="Project directory to extend (default: current directory)",
    )
    parser.add_argument(
        "--app-spec",
        type=Path,
        default=None,
        metavar="FILE",
        help="Original app spec for feature comparison (required if no FEATURES)",
    )
    _add_common_arguments(parser)


def _add_install_arguments(parser: argparse.ArgumentParser) -> None:
    """Add arguments for the install command."""
    parser.add_argument(
        "--force",
        action="store_true",
        help="Overwrite existing skills without prompting",
    )


def _add_worktree_arguments(parser: argparse.ArgumentParser) -> None:
    """Add arguments for the worktree command."""
    parser.add_argument(
        "path",
        type=Path,
        metavar="PATH",
        help="Path where the worktree should be created",
    )
    parser.add_argument(
        "--include",
        type=str,
        default=None,
        metavar="FILES",
        help="Comma-separated list of additional files/dirs to copy",
    )
    parser.add_argument(
        "--spec",
        type=Path,
        default=None,
        metavar="FILE",
        help="Spec file to use (auto-detected if not specified)",
    )
    parser.add_argument(
        "--branch",
        type=str,
        default=None,
        metavar="NAME",
        help="Branch name (auto-generated if not specified)",
    )
    parser.add_argument(
        "--format",
        type=str,
        choices=get_available_renderers(),
        default=os.environ.get("AUTO_CODE_OUTPUT_FORMAT", "rich"),
        help="Output format: rich (default), plain, json",
    )
    parser.add_argument(
        "--no-deps",
        action="store_true",
        help="Skip dependency installation",
    )
    parser.add_argument(
        "--no-venv",
        action="store_true",
        help="Skip Python venv creation",
    )
    parser.add_argument(
        "--run",
        action="store_true",
        help="Auto-run agent after setup",
    )


def create_parser() -> argparse.ArgumentParser:
    """Create the main argument parser with subcommands."""
    parser = argparse.ArgumentParser(
        prog="auto-code",
        description="Autonomous Coding Agent - Build applications from specifications",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  auto-code build ./spec.txt
  auto-code build ./spec.txt -o ./my-project -n 10
  auto-code extend ./features.txt
  auto-code extend --app-spec ./app.txt
  auto-code install

Providers:
  claude  - Claude Agent SDK (default)
            Auth: ANTHROPIC_API_KEY or CLAUDE_CODE_OAUTH_TOKEN
  google  - Google ADK with Gemini models
            Auth: GOOGLE_API_KEY

Environment Variables:
  AUTO_CODE_DEFAULT_PROVIDER  - Set default provider (claude or google)
  AUTO_CODE_OUTPUT_FORMAT     - Set default output format (rich, plain, json)
  AUTO_CODE_NO_CLEANUP        - Set to 'true' to disable cleanup by default
""",
    )

    subparsers = parser.add_subparsers(dest="command", metavar="<command>")

    # Build subcommand
    build_parser = subparsers.add_parser(
        "build",
        help="Build a new application from a specification",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  auto-code build ./my_app_spec.txt
  auto-code build ./spec.txt -o ./my-project
  auto-code build ./spec.txt -n 10 --provider google
""",
    )
    _add_build_arguments(build_parser)

    # Extend subcommand
    extend_parser = subparsers.add_parser(
        "extend",
        help="Add features to an existing project",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  auto-code extend ./new_features.txt
  auto-code extend ./features.txt -p ./my-project
  auto-code extend --app-spec ./original_app_spec.txt
""",
    )
    _add_extend_arguments(extend_parser)

    # Install subcommand
    install_parser = subparsers.add_parser(
        "install",
        help="Install Claude Code skills",
    )
    _add_install_arguments(install_parser)

    # Init subcommand
    subparsers.add_parser(
        "init",
        help="Interactive setup for first-time users",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
This command guides you through:
  - Setting up your API key
  - Configuring your preferred provider
  - Verifying prerequisites (git, ripgrep)
  - Generating an example app specification

After running this, you'll be ready to use auto-code build.
""",
    )

    # Version subcommand
    subparsers.add_parser(
        "version",
        help="Show version information",
    )

    # Worktree subcommand
    worktree_parser = subparsers.add_parser(
        "worktree",
        help="Create an isolated worktree for autonomous coding",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  auto-code worktree ../my-feature
  auto-code worktree ./experiment --include .env,.mcp_config.json
  auto-code worktree ./new-branch --branch feature/my-feature
  auto-code worktree ./quick-fix --run

Requirements:
  This command requires access to auto-code source code.
  Either install as editable (pip install -e .) or set AUTO_CODE_SOURCE env var.
""",
    )
    _add_worktree_arguments(worktree_parser)

    return parser


def install_skills(force: bool = False) -> None:
    """Install all skill definitions to user's Claude skills directory."""
    # Find the skill directory relative to this package
    package_dir = Path(__file__).parent.parent.parent
    skill_source = package_dir / "skill"

    if not skill_source.exists():
        print(f"Error: Skill source directory not found at {skill_source}")
        print("If installed via pip, the skill may need to be installed manually.")
        sys.exit(1)

    skills_base = Path.home() / ".claude" / "skills"
    skills_base.mkdir(parents=True, exist_ok=True)

    # Find all skill subdirectories (those containing SKILL.md)
    skill_dirs = [
        d for d in skill_source.iterdir() if d.is_dir() and (d / "SKILL.md").exists()
    ]

    if not skill_dirs:
        print("Error: No skills found in package")
        sys.exit(1)

    # Check for existing skills
    existing = [d.name for d in skill_dirs if (skills_base / d.name).exists()]
    if existing and not force:
        print(f"Skills already exist: {', '.join(existing)}")
        response = input("Overwrite all? [y/N]: ").strip().lower()
        if response != "y":
            print("Cancelled.")
            return
        for name in existing:
            shutil.rmtree(skills_base / name)
    elif existing and force:
        for name in existing:
            shutil.rmtree(skills_base / name)

    # Install each skill
    installed = []
    for skill_dir in skill_dirs:
        dest = skills_base / skill_dir.name
        shutil.copytree(skill_dir, dest)
        installed.append(skill_dir.name)

    print(f"Installed {len(installed)} skills to {skills_base}:")
    for name in installed:
        print(f"  - {name}")
    print("\nAvailable commands in Claude Code:")
    print("  /generate-spec         - Generate app_spec.txt from codebase")
    print("  /generate-feature-spec - Generate features_spec.txt for extension mode")


def apply_config_defaults() -> None:
    """
    Load config from ~/.auto-code/config.json and set environment variables.

    Config values are applied if not already set via environment variables.
    Priority: env vars > config file > hardcoded defaults
    """
    config = load_config()
    if config is None:
        return

    # Apply API key if not already set
    if "api_key" in config:
        provider = config.get("provider", "claude")
        if provider == "claude":
            if not os.environ.get("ANTHROPIC_API_KEY") and not os.environ.get(
                "CLAUDE_CODE_OAUTH_TOKEN"
            ):
                os.environ["ANTHROPIC_API_KEY"] = config["api_key"]
        elif provider == "google":
            if not os.environ.get("GOOGLE_API_KEY"):
                os.environ["GOOGLE_API_KEY"] = config["api_key"]

    # Apply provider default if not already set
    if "provider" in config and not os.environ.get("AUTO_CODE_DEFAULT_PROVIDER"):
        os.environ["AUTO_CODE_DEFAULT_PROVIDER"] = config["provider"]

    # Apply format default if not already set
    if "format" in config and not os.environ.get("AUTO_CODE_OUTPUT_FORMAT"):
        os.environ["AUTO_CODE_OUTPUT_FORMAT"] = config["format"]


def check_auth(provider_name: str) -> None:
    """
    Check for authentication credentials based on provider.

    Args:
        provider_name: Name of the provider ('claude' or 'google')
    """
    if provider_name == "claude":
        api_key = os.environ.get("ANTHROPIC_API_KEY")
        oauth_token = os.environ.get("CLAUDE_CODE_OAUTH_TOKEN")

        if not api_key and not oauth_token:
            print("Error: No authentication found for Claude provider.")
            print()
            print("Set one of these environment variables:")
            print("  ANTHROPIC_API_KEY        - API key from console.anthropic.com")
            print("  CLAUDE_CODE_OAUTH_TOKEN  - OAuth token (run 'claude setup-token')")
            sys.exit(1)

    elif provider_name == "google":
        api_key = os.environ.get("GOOGLE_API_KEY")

        if not api_key:
            print("Error: No authentication found for Google provider.")
            print()
            print("Set this environment variable:")
            print("  GOOGLE_API_KEY  - API key from Google AI Studio")
            sys.exit(1)


def run_build_command(args: argparse.Namespace) -> None:
    """Execute the build (greenfield) command."""
    # Validate spec file exists
    if not args.spec.exists():
        print(f"Error: Spec file not found: {args.spec}")
        sys.exit(1)

    # Validate --mcp-config file exists if provided
    if args.mcp_config is not None and not args.mcp_config.exists():
        print(f"Error: MCP config file not found: {args.mcp_config}")
        sys.exit(1)

    # Determine provider and model
    provider_name = args.provider or get_default_provider_name()
    model = args.model or get_default_model(provider_name)

    # Check authentication
    check_auth(provider_name)

    # Create renderer
    renderer = get_renderer(args.format)

    try:
        asyncio.run(
            run_autonomous_agent(
                project_dir=args.output,
                spec_path=args.spec,
                model=model,
                max_iterations=args.max_sessions,
                mode="greenfield",
                features_spec_path=None,
                mcp_config_path=args.mcp_config,
                provider_name=provider_name,
                renderer=renderer,
                cleanup=not args.no_cleanup,
                debug_log=args.debug_log,
            )
        )
    except KeyboardInterrupt:
        print("\n\nInterrupted by user")
        print("To resume, run the same command again")


def run_worktree_command(args: argparse.Namespace) -> None:
    """Execute the worktree command."""
    from autonomous_coding.worktree import (
        run_agent_in_worktree,
        setup_worktree,
    )

    # Parse includes
    includes = None
    if args.include:
        includes = [s.strip() for s in args.include.split(",") if s.strip()]

    # Create renderer for progress indicators
    renderer = get_renderer(args.format)

    try:
        worktree_path, branch_name, mode = setup_worktree(
            worktree_path=args.path,
            includes=includes,
            spec_file=args.spec,
            branch_name=args.branch,
            skip_deps=args.no_deps,
            skip_venv=args.no_venv,
            renderer=renderer,
        )

        # Auto-run if requested
        if args.run:
            if args.no_venv:
                print("Error: Cannot use --run with --no-venv")
                sys.exit(1)

            # Determine spec file path in worktree
            if args.spec:
                spec_name = args.spec.name
            else:
                # Use auto-detected spec
                spec_name = (
                    "app_spec.txt" if mode == "build" else "features_spec.txt"
                )

            print()
            print("Starting auto-code agent...")
            run_agent_in_worktree(worktree_path, mode, Path(spec_name))

    except ValueError as e:
        print(f"Error: {e}")
        sys.exit(1)
    except subprocess.CalledProcessError as e:
        print(f"Error: Command failed: {e.cmd}")
        sys.exit(1)


def run_extend_command(args: argparse.Namespace) -> None:
    """Execute the extend command."""
    # Validate mutual exclusivity
    if args.features is None and args.app_spec is None:
        print("Error: Either FEATURES path or --app-spec is required")
        print()
        print("Usage:")
        print("  auto-code extend ./features.txt")
        print("  auto-code extend --app-spec ./app.txt")
        sys.exit(1)

    # Validate files exist
    if args.features and not args.features.exists():
        print(f"Error: Features spec not found: {args.features}")
        sys.exit(1)

    if args.app_spec and not args.app_spec.exists():
        print(f"Error: App spec not found: {args.app_spec}")
        sys.exit(1)

    # Validate project directory exists
    if not args.project.exists():
        print(f"Error: Project directory does not exist: {args.project}")
        sys.exit(1)

    # Validate --mcp-config file exists if provided
    if args.mcp_config is not None and not args.mcp_config.exists():
        print(f"Error: MCP config file not found: {args.mcp_config}")
        sys.exit(1)

    # Determine provider and model
    provider_name = args.provider or get_default_provider_name()
    model = args.model or get_default_model(provider_name)

    # Check authentication
    check_auth(provider_name)

    # Create renderer
    renderer = get_renderer(args.format)

    try:
        asyncio.run(
            run_autonomous_agent(
                project_dir=args.project,
                spec_path=args.app_spec,
                model=model,
                max_iterations=args.max_sessions,
                mode="extend",
                features_spec_path=args.features,
                mcp_config_path=args.mcp_config,
                provider_name=provider_name,
                renderer=renderer,
                cleanup=not args.no_cleanup,
                debug_log=args.debug_log,
            )
        )
    except KeyboardInterrupt:
        print("\n\nInterrupted by user")
        print("To resume, run the same command again")


def main() -> None:
    """Main entry point for the CLI."""
    # Load config file and apply defaults before parsing args
    apply_config_defaults()

    parser = create_parser()
    args = parser.parse_args()

    # Show help if no command provided
    if args.command is None:
        parser.print_help()
        sys.exit(0)

    if args.command == "version":
        try:
            from autonomous_coding import __version__

            print(f"auto-code {__version__}")
        except ImportError:
            print("auto-code (version unknown)")
        return

    if args.command == "install":
        install_skills(force=args.force)
        return

    if args.command == "init":
        run_init()
        return

    if args.command == "build":
        run_build_command(args)
        return

    if args.command == "extend":
        run_extend_command(args)
        return

    if args.command == "worktree":
        run_worktree_command(args)
        return


if __name__ == "__main__":
    main()
