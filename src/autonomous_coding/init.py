"""
Interactive initialization for auto-code.

This module provides functions for setting up auto-code with an interactive
first-time setup experience.
"""

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Dict, Optional, Tuple


def check_existing_api_key() -> Optional[str]:
    """
    Check for existing API keys in environment variables.

    Returns:
        The API key if found, None otherwise.
    """
    # Check Claude keys
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if api_key:
        return api_key

    oauth_token = os.environ.get("CLAUDE_CODE_OAUTH_TOKEN")
    if oauth_token:
        return oauth_token

    # Check Google key
    google_key = os.environ.get("GOOGLE_API_KEY")
    if google_key:
        return google_key

    return None


def prompt_for_api_key() -> Tuple[str, str]:
    """
    Interactively prompt user for API key.

    Returns:
        Tuple of (provider, api_key)
    """
    print("Welcome to auto-code! Let's get you set up.")
    print()
    print("Which LLM provider would you like to use?")
    print("  1) Claude (Anthropic) - Recommended")
    print("  2) Google (Gemini)")
    print()

    while True:
        choice = input("Enter choice [1]: ").strip() or "1"
        if choice in ["1", "2"]:
            break
        print("Invalid choice. Please enter 1 or 2.")

    if choice == "1":
        print()
        print("You'll need an Anthropic API key.")
        print("Get one at: https://console.anthropic.com/settings/keys")
        print()
        api_key = input("Enter your Anthropic API key: ").strip()
        return "claude", api_key
    else:
        print()
        print("You'll need a Google API key.")
        print("Get one at: https://aistudio.google.com/app/apikey")
        print()
        api_key = input("Enter your Google API key: ").strip()
        return "google", api_key


def get_config_path() -> Path:
    """
    Get the path to the config file.

    Returns:
        Path to ~/.auto-code/config.json
    """
    config_dir = Path.home() / ".auto-code"
    config_dir.mkdir(parents=True, exist_ok=True)
    return config_dir / "config.json"


def load_config() -> Optional[Dict[str, str]]:
    """
    Load config from ~/.auto-code/config.json.

    Returns:
        Config dict if file exists, None otherwise.
    """
    config_path = get_config_path()
    if not config_path.exists():
        return None

    try:
        with open(config_path, "r") as f:
            return json.load(f)
    except (json.JSONDecodeError, IOError) as e:
        print(f"Warning: Could not load config file: {e}")
        return None


def save_config(provider: str, api_key: str, format: str = "rich") -> None:
    """
    Save config to ~/.auto-code/config.json.

    Args:
        provider: Provider name ('claude' or 'google')
        api_key: API key
        format: Output format ('rich', 'plain', or 'json')
    """
    config_path = get_config_path()
    config = {
        "provider": provider,
        "api_key": api_key,
        "format": format,
    }

    try:
        with open(config_path, "w") as f:
            json.dump(config, f, indent=2)
        # Set restrictive permissions (owner read/write only) to protect API key
        os.chmod(config_path, 0o600)
        print(f"✓ Config saved to {config_path}")
    except IOError as e:
        print(f"Warning: Could not save config file: {e}")
        print("You can still use auto-code by setting environment variables.")


def verify_prerequisites() -> Tuple[bool, list[str]]:
    """
    Verify that required prerequisites are installed.

    Returns:
        Tuple of (all_ok, warnings)
    """
    warnings = []
    all_ok = True

    # Check for git
    try:
        subprocess.run(
            ["git", "--version"],
            capture_output=True,
            check=True,
        )
    except (subprocess.CalledProcessError, FileNotFoundError):
        print("✗ git not found")
        print("  Install from: https://git-scm.com/downloads")
        all_ok = False

    # Check for ripgrep (optional, needed for Google provider)
    try:
        subprocess.run(
            ["rg", "--version"],
            capture_output=True,
            check=True,
        )
    except (subprocess.CalledProcessError, FileNotFoundError):
        warnings.append(
            "ripgrep not found (recommended for Google provider)\n"
            "  Install from: https://github.com/BurntSushi/ripgrep#installation"
        )

    if all_ok:
        print("✓ Prerequisites verified")

    if warnings:
        print()
        print("Warnings:")
        for warning in warnings:
            print(f"  {warning}")

    return all_ok, warnings


def generate_example_spec(output_path: Optional[Path] = None) -> None:
    """
    Generate example app specification file.

    Args:
        output_path: Where to write the file (default: ./example_app_spec.txt)
    """
    if output_path is None:
        output_path = Path("example_app_spec.txt")

    # Check if file already exists
    if output_path.exists():
        response = input(f"{output_path} already exists. Overwrite? [y/N]: ").strip().lower()
        if response != "y":
            print("Cancelled.")
            return

    # Find the template file
    package_dir = Path(__file__).parent
    template_path = package_dir / "templates" / "example_app_spec.txt"

    if not template_path.exists():
        # Fallback: create a simple example inline
        example_spec = """# Todo List Web Application

## Project Description
A simple todo list web application that allows users to create, read, update, and delete todo items.

## Tech Stack
- Frontend: React with TypeScript
- Backend: Node.js with Express
- Database: SQLite
- Styling: Tailwind CSS

## Features

### 1. Todo CRUD Operations
- Create new todo items with a title and description
- Mark todos as complete/incomplete
- Edit existing todo items
- Delete todo items

### 2. Todo Filtering
- View all todos
- Filter by completed/incomplete status
- Search todos by title

### 3. Data Persistence
- All todos stored in SQLite database
- Data persists across server restarts

## Database Schema

### Todos Table
- id: INTEGER PRIMARY KEY AUTOINCREMENT
- title: TEXT NOT NULL
- description: TEXT
- completed: BOOLEAN DEFAULT 0
- created_at: TIMESTAMP DEFAULT CURRENT_TIMESTAMP

## API Endpoints

### GET /api/todos
- Returns list of all todos
- Query params: ?status=completed|incomplete

### POST /api/todos
- Creates a new todo
- Body: { title, description }

### PUT /api/todos/:id
- Updates a todo
- Body: { title?, description?, completed? }

### DELETE /api/todos/:id
- Deletes a todo

## UI Requirements
- Clean, modern interface
- Responsive design (works on mobile and desktop)
- Real-time updates when todos are modified
- Loading states for async operations
- Error handling with user-friendly messages
"""
        with open(output_path, "w") as f:
            f.write(example_spec)
    else:
        # Copy template
        shutil.copy(template_path, output_path)

    print(f"✓ Example spec generated: {output_path}")
    print()
    print("Next steps:")
    print(f"  1. Review and customize {output_path}")
    print(f"  2. Run: auto-code build {output_path}")
    print()


def run_init() -> None:
    """
    Run the interactive initialization flow.
    """
    print("=" * 60)
    print("auto-code - Interactive Setup")
    print("=" * 60)
    print()

    # Step 1: Check for existing API key
    existing_key = check_existing_api_key()
    if existing_key:
        print("✓ API key found in environment variables")
        print()
        should_save = input("Save config to ~/.auto-code/config.json? [Y/n]: ").strip().lower()
        if should_save != "n":
            # Determine provider from env vars
            if os.environ.get("ANTHROPIC_API_KEY") or os.environ.get("CLAUDE_CODE_OAUTH_TOKEN"):
                provider = "claude"
            else:
                provider = "google"
            save_config(provider, existing_key)
            print()
    else:
        # Step 2: Prompt for API key
        provider, api_key = prompt_for_api_key()
        print()

        # Step 3: Save config
        should_save = input("Save config to ~/.auto-code/config.json? [Y/n]: ").strip().lower()
        if should_save != "n":
            save_config(provider, api_key)
            print()

            # Set environment variable for this session
            if provider == "claude":
                os.environ["ANTHROPIC_API_KEY"] = api_key
            else:
                os.environ["GOOGLE_API_KEY"] = api_key

    # Step 4: Verify prerequisites
    print("Checking prerequisites...")
    all_ok, warnings = verify_prerequisites()
    print()

    if not all_ok:
        print("Please install missing prerequisites and try again.")
        sys.exit(1)

    # Step 5: Generate example spec
    should_generate = input("Generate example app spec? [Y/n]: ").strip().lower()
    if should_generate != "n":
        print()
        generate_example_spec()

    print("=" * 60)
    print("Setup complete! You're ready to use auto-code.")
    print("=" * 60)
