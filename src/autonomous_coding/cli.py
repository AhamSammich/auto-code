"""
Command-line interface for auto-code.
"""

import argparse
import asyncio
import os
import shutil
import sys
from pathlib import Path

from autonomous_coding.agent import run_autonomous_agent
from autonomous_coding.output import get_available_renderers, get_renderer
from autonomous_coding.providers import (
    AVAILABLE_PROVIDERS,
    get_default_provider_name,
    get_provider,
)


def parse_args() -> argparse.Namespace:
    """Parse command line arguments."""
    parser = argparse.ArgumentParser(
        description="Autonomous Coding Agent - Build applications from specs",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Build a new app from scratch (using default provider)
  auto-code --spec ./my_app_spec.txt
  auto-code --spec ./spec.txt --project-dir ./output --max-iterations 10

  # Use a specific provider
  auto-code --spec ./spec.txt --provider google
  auto-code --spec ./spec.txt --provider claude --model claude-sonnet-4-5-20250929

  # Extend existing project with specific features
  auto-code --extend ./features.txt
  auto-code --extend ./features.txt --project-dir ./my-project

  # Extend using app spec for feature comparison
  auto-code --extend --spec ./app.txt

  # Default behavior - cleanup after completion
  auto-code --spec ./my_app_spec.txt

  # Disable cleanup - keep all files in project directory
  auto-code --spec ./my_app_spec.txt --no-cleanup

  # Save debug log for troubleshooting
  auto-code --spec ./my_app_spec.txt --debug-log

  # Install Claude Code skills
  auto-code --install-skills

Providers:
  claude  - Claude Agent SDK (default)
            Auth: ANTHROPIC_API_KEY or CLAUDE_CODE_OAUTH_TOKEN
  google  - Google ADK with Gemini models
            Auth: GOOGLE_API_KEY

Environment Variables:
  AUTO_CODE_DEFAULT_PROVIDER  - Set default provider (claude or google)
""",
    )

    parser.add_argument(
        "--spec",
        type=Path,
        help="Path to the application specification file (required for greenfield mode)",
    )

    parser.add_argument(
        "--extend",
        nargs="?",
        const="",  # Used when --extend without path
        default=None,
        metavar="FEATURES_SPEC",
        help="Extend existing project. Optionally specify features spec path.",
    )

    parser.add_argument(
        "--project-dir",
        type=Path,
        default=None,
        help="Directory for the project (default: ./autonomous_project for greenfield, current dir for extend)",
    )

    parser.add_argument(
        "--max-iterations",
        type=int,
        default=20,
        help="Maximum number of agent iterations (default: 20)",
    )

    parser.add_argument(
        "--provider",
        type=str,
        choices=AVAILABLE_PROVIDERS,
        default=None,
        help="LLM provider to use (default: from AUTO_CODE_DEFAULT_PROVIDER or 'claude')",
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
        help="Path to MCP configuration JSON file for additional MCP servers",
    )

    parser.add_argument(
        "--install-skills",
        action="store_true",
        help="Install all Claude Code skills to ~/.claude/skills/",
    )

    parser.add_argument(
        "--output",
        type=str,
        choices=get_available_renderers(),
        default="plain",
        help="Output format: plain (default), rich (colors/boxes), json (machine-readable)",
    )

    parser.add_argument(
        "--no-cleanup",
        action="store_true",
        help="Disable automatic cleanup of session files (default: cleanup enabled)",
    )

    parser.add_argument(
        "--debug-log",
        action="store_true",
        help="Save agent output to .auto-code/<timestamp>/agent_output.log for debugging",
    )

    return parser.parse_args()


def install_skills() -> None:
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
    if existing:
        print(f"Skills already exist: {', '.join(existing)}")
        response = input("Overwrite all? [y/N]: ").strip().lower()
        if response != "y":
            print("Cancelled.")
            return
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
    print("  /auto-code           - Run autonomous coding agent")
    print("  /generate-spec       - Generate app_spec.txt from codebase")
    print("  /generate-feature-spec - Generate features_spec.txt for extension mode")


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


def main() -> None:
    """Main entry point for the CLI."""
    args = parse_args()

    if args.install_skills:
        install_skills()
        return

    # Determine mode from --extend flag
    mode = "extend" if args.extend is not None else "greenfield"
    features_spec_path = None

    if mode == "extend":
        # --extend with path = features spec provided
        if args.extend:  # Non-empty string (path provided)
            features_spec_path = Path(args.extend)
            if not features_spec_path.exists():
                print(f"Error: Features spec not found: {features_spec_path}")
                sys.exit(1)
        # --extend without path = needs --spec for comparison
        elif args.spec is None:
            print("Error: --extend requires either a features spec path or --spec")
            print("Usage: auto-code --extend ./features.txt")
            print("   or: auto-code --extend --spec ./app.txt")
            sys.exit(1)
    else:
        # Greenfield mode requires --spec
        if args.spec is None:
            print("Error: --spec is required")
            print("Usage: auto-code --spec ./path/to/spec.txt")
            sys.exit(1)

    # Validate spec file exists (if provided)
    if args.spec is not None and not args.spec.exists():
        print(f"Error: Spec file not found: {args.spec}")
        sys.exit(1)

    # Set default project_dir based on mode
    if args.project_dir is None:
        if mode == "extend":
            args.project_dir = Path.cwd()
        else:
            args.project_dir = Path("./autonomous_project")

    # Validate --mcp-config file exists if provided
    if args.mcp_config is not None:
        if not args.mcp_config.exists():
            print(f"Error: MCP config file not found: {args.mcp_config}")
            sys.exit(1)

    # Determine provider
    provider_name = args.provider or get_default_provider_name()
    provider_class = get_provider(provider_name)

    # Use provider's default model if not specified
    model = args.model or provider_class(mode).default_model

    # Check authentication for the selected provider
    check_auth(provider_name)

    # Create output renderer
    renderer = get_renderer(args.output)

    try:
        asyncio.run(
            run_autonomous_agent(
                project_dir=args.project_dir,
                spec_path=args.spec,
                model=model,
                max_iterations=args.max_iterations,
                mode=mode,
                features_spec_path=features_spec_path,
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


if __name__ == "__main__":
    main()
