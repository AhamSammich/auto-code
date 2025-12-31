"""
Prompt Loading Utilities
========================

Functions for loading prompt templates from the prompts directory.
"""

import importlib.resources
import shutil
from pathlib import Path


def _get_prompts_dir() -> Path:
    """Get path to bundled prompts using importlib.resources."""
    return Path(str(importlib.resources.files("autonomous_coding"))) / "prompts"


def load_prompt(name: str) -> str:
    """Load a prompt template from the prompts directory."""
    prompts_dir = _get_prompts_dir()
    prompt_path = prompts_dir / f"{name}.md"
    return prompt_path.read_text()


def get_initializer_prompt(mode: str = "greenfield") -> str:
    """
    Load the initializer prompt for the specified mode.

    Args:
        mode: Either "greenfield" (new project) or "extend" (existing project)
    """
    if mode == "extend":
        return load_prompt("extension_initializer_prompt")
    return load_prompt("initializer_prompt")


def get_coding_prompt(mode: str = "greenfield") -> str:
    """
    Load the coding agent prompt for the specified mode.

    Args:
        mode: Either "greenfield" (new project) or "extend" (existing project)
    """
    if mode == "extend":
        return load_prompt("extension_coding_prompt")
    return load_prompt("coding_prompt")


def copy_spec_to_project(project_dir: Path, spec_path: Path) -> None:
    """
    Copy the user's app spec file into the project directory for the agent to read.

    Args:
        project_dir: Target project directory
        spec_path: Path to the user's specification file
    """
    spec_dest = project_dir / "app_spec.txt"
    if not spec_dest.exists():
        shutil.copy(spec_path, spec_dest)
        print(f"Copied {spec_path.name} to project directory")


def copy_features_spec_to_project(project_dir: Path, features_spec_path: Path) -> None:
    """
    Copy the user's features spec file into the project directory for the agent to read.

    Args:
        project_dir: Target project directory
        features_spec_path: Path to the user's features specification file
    """
    dest = project_dir / "features_spec.txt"
    if not dest.exists():
        shutil.copy(features_spec_path, dest)
        print(f"Copied {features_spec_path.name} to project directory as features_spec.txt")
