"""
Provider Factory
================

Factory functions for creating LLM provider instances.
Supports multiple providers (Claude, Google) with a unified interface.
"""

import os
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from autonomous_coding.providers.base import BaseProvider

AVAILABLE_PROVIDERS = ["claude", "google"]
DEFAULT_PROVIDER = "claude"


def get_default_provider_name() -> str:
    """
    Get default provider name from environment or fallback.

    Returns:
        Provider name from AUTO_CODE_DEFAULT_PROVIDER env var,
        or DEFAULT_PROVIDER if not set.
    """
    return os.environ.get("AUTO_CODE_DEFAULT_PROVIDER", DEFAULT_PROVIDER)


def get_provider(provider_name: str) -> type["BaseProvider"]:
    """
    Factory function to get provider class by name.

    Args:
        provider_name: Name of the provider ('claude' or 'google')

    Returns:
        The provider class (not an instance)

    Raises:
        ValueError: If provider_name is not in AVAILABLE_PROVIDERS
    """
    if provider_name == "claude":
        from autonomous_coding.providers.claude import ClaudeProvider

        return ClaudeProvider
    elif provider_name == "google":
        from autonomous_coding.providers.google import GoogleProvider

        return GoogleProvider
    else:
        raise ValueError(
            f"Unknown provider: {provider_name}. Available: {AVAILABLE_PROVIDERS}"
        )


def get_default_model(provider_name: str) -> str:
    """
    Get the default model for a given provider.

    Args:
        provider_name: Name of the provider ('claude' or 'google')

    Returns:
        Default model identifier for the provider

    Raises:
        ValueError: If provider_name is not in AVAILABLE_PROVIDERS
    """
    if provider_name == "claude":
        from autonomous_coding.providers.claude import DEFAULT_CLAUDE_MODEL

        return DEFAULT_CLAUDE_MODEL
    elif provider_name == "google":
        from autonomous_coding.providers.google import DEFAULT_GOOGLE_MODEL

        return DEFAULT_GOOGLE_MODEL
    else:
        raise ValueError(
            f"Unknown provider: {provider_name}. Available: {AVAILABLE_PROVIDERS}"
        )


__all__ = [
    "AVAILABLE_PROVIDERS",
    "DEFAULT_PROVIDER",
    "get_default_model",
    "get_default_provider_name",
    "get_provider",
]
