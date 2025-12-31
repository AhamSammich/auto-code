"""
Command-line interface for autonomous-coding.
"""

import argparse
import asyncio
import os
import shutil
import sys
from pathlib import Path

from autonomous_coding.agent import run_autonomous_agent


DEFAULT_MODEL = "claude-sonnet-4-5-20250929"


def parse_args() -> argparse.Namespace:
    """Parse command line arguments."""
    parser = argparse.ArgumentParser(
        description="Autonomous Coding Agent - Build applications from specs",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Build a new app from scratch (greenfield mode)
  autonomous-coding --spec ./my_app_spec.txt
  autonomous-coding --spec ./spec.txt --project-dir ./output --max-iterations 10

  # Add features to an existing project (extend mode)
  autonomous-coding --spec ./new_features.txt --mode extend
  autonomous-coding --spec ./features.txt --mode extend --project-dir ./my-project

  # Install Claude Code skill
  autonomous-coding --install-skill

Authentication:
  Set one of these environment variables:
    ANTHROPIC_API_KEY        - API key from console.anthropic.com
    CLAUDE_CODE_OAUTH_TOKEN  - OAuth token (run 'claude setup-token')
""",
    )

    parser.add_argument(
        "--spec",
        type=Path,
        help="Path to the application specification file (required unless --install-skill)",
    )

    parser.add_argument(
        "--mode",
        type=str,
        choices=["greenfield", "extend"],
        default="greenfield",
        help="Mode: 'greenfield' builds new app, 'extend' adds features to existing project (default: greenfield)",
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
        "--model",
        type=str,
        default=DEFAULT_MODEL,
        help=f"Claude model to use (default: {DEFAULT_MODEL})",
    )

    parser.add_argument(
        "--features-spec",
        type=Path,
        default=None,
        help="Path to features specification file (extend mode only). Limits features to those listed.",
    )

    parser.add_argument(
        "--mcp-config",
        type=Path,
        default=None,
        help="Path to MCP configuration JSON file for additional MCP servers",
    )

    parser.add_argument(
        "--install-skill",
        action="store_true",
        help="Install the Claude Code skill to ~/.claude/skills/",
    )

    return parser.parse_args()


def install_skill() -> None:
    """Install skill definition to user's Claude skills directory."""
    # Find the skill directory relative to this package
    package_dir = Path(__file__).parent.parent.parent
    skill_source = package_dir / "skill"

    if not skill_source.exists():
        print(f"Error: Skill source directory not found at {skill_source}")
        print("If installed via pip, the skill may need to be installed manually.")
        sys.exit(1)

    skill_dest = Path.home() / ".claude" / "skills" / "autonomous-coding"

    if skill_dest.exists():
        print(f"Skill already exists at {skill_dest}")
        response = input("Overwrite? [y/N]: ").strip().lower()
        if response != "y":
            print("Cancelled.")
            return
        shutil.rmtree(skill_dest)

    skill_dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(skill_source, skill_dest)
    print(f"Installed skill to {skill_dest}")
    print("\nYou can now use /autonomous-coding in Claude Code")


def check_auth() -> None:
    """Check for authentication credentials."""
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    oauth_token = os.environ.get("CLAUDE_CODE_OAUTH_TOKEN")

    if not api_key and not oauth_token:
        print("Error: No authentication found.")
        print()
        print("Set one of these environment variables:")
        print("  ANTHROPIC_API_KEY        - API key from console.anthropic.com")
        print("  CLAUDE_CODE_OAUTH_TOKEN  - OAuth token (run 'claude setup-token')")
        sys.exit(1)


def main() -> None:
    """Main entry point for the CLI."""
    args = parse_args()

    if args.install_skill:
        install_skill()
        return

    # Validate spec file is provided
    if args.spec is None:
        print("Error: --spec is required")
        print("Usage: autonomous-coding --spec ./path/to/spec.txt")
        sys.exit(1)

    # Validate spec file exists
    if not args.spec.exists():
        print(f"Error: Spec file not found: {args.spec}")
        sys.exit(1)

    # Set default project_dir based on mode
    if args.project_dir is None:
        if args.mode == "extend":
            args.project_dir = Path.cwd()
        else:
            args.project_dir = Path("./autonomous_project")

    # Validate --features-spec is only used with extend mode
    if args.features_spec is not None:
        if args.mode != "extend":
            print("Error: --features-spec can only be used with --mode extend")
            sys.exit(1)
        if not args.features_spec.exists():
            print(f"Error: Features spec file not found: {args.features_spec}")
            sys.exit(1)

    # Validate --mcp-config file exists if provided
    if args.mcp_config is not None:
        if not args.mcp_config.exists():
            print(f"Error: MCP config file not found: {args.mcp_config}")
            sys.exit(1)

    # Check authentication
    check_auth()

    try:
        asyncio.run(
            run_autonomous_agent(
                project_dir=args.project_dir,
                spec_path=args.spec,
                model=args.model,
                max_iterations=args.max_iterations,
                mode=args.mode,
                features_spec_path=args.features_spec,
                mcp_config_path=args.mcp_config,
            )
        )
    except KeyboardInterrupt:
        print("\n\nInterrupted by user")
        print("To resume, run the same command again")


if __name__ == "__main__":
    main()
