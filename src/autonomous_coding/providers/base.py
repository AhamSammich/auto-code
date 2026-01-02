"""
Base Provider
=============

Abstract base class defining the unified interface for LLM providers.
All provider implementations (Claude, Google, etc.) must inherit from this class.
"""

from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any, AsyncIterator, Optional

from autonomous_coding.process_tracker import ProcessTracker


class BaseProvider(ABC):
    """
    Abstract base class for LLM providers.

    Defines the common interface that all provider implementations must follow.
    This enables the autonomous coding agent to work with different LLM backends
    (Claude, Google Gemini, etc.) through a unified API.
    """

    @property
    @abstractmethod
    def name(self) -> str:
        """
        Provider name identifier.

        Returns:
            Provider name (e.g., 'claude', 'google')
        """

    @property
    @abstractmethod
    def default_model(self) -> str:
        """
        Default model for this provider.

        Returns:
            Default model identifier (e.g., 'claude-sonnet-4-5-20250929')
        """

    @property
    @abstractmethod
    def supported_features(self) -> set[str]:
        """
        Set of feature names this provider supports.

        Common features include:
        - 'mcp': Model Context Protocol support
        - 'tool_use': Function/tool calling
        - 'streaming': Streaming responses
        - 'thinking': Extended thinking/reasoning

        Returns:
            Set of supported feature names
        """

    @abstractmethod
    def validate_auth(self) -> bool:
        """
        Check if required credentials are available.

        Each provider requires different environment variables:
        - Claude: ANTHROPIC_API_KEY
        - Google: GOOGLE_API_KEY

        Returns:
            True if credentials are available, False otherwise
        """

    @abstractmethod
    async def create_session(
        self,
        project_dir: Path,
        model: Optional[str] = None,
        system_prompt: Optional[str] = None,
        mcp_config: Optional[dict[str, Any]] = None,
    ) -> None:
        """
        Initialize a provider session.

        Sets up the provider client/agent with the given configuration.
        Must be called before run().

        Args:
            project_dir: Project directory path for file operations
            model: Model identifier (uses default_model if None)
            system_prompt: System prompt for the agent
            mcp_config: MCP server configuration dict
        """

    @abstractmethod
    async def run(self, prompt: str) -> AsyncIterator[Any]:
        """
        Execute prompt and yield response events.

        Sends the prompt to the LLM and yields events as they arrive.
        Event types vary by provider but typically include:
        - Text content events
        - Tool use events
        - Completion events

        Args:
            prompt: The user prompt to send

        Yields:
            Provider-specific response events
        """

    @abstractmethod
    async def close(self) -> None:
        """
        Clean up resources.

        Called when the session is complete. Should release any
        connections, file handles, or other resources.
        """

    def supports_feature(self, feature: str) -> bool:
        """
        Check if this provider supports a specific feature.

        Args:
            feature: Feature name to check

        Returns:
            True if the feature is supported, False otherwise
        """
        return feature in self.supported_features

    @property
    def process_tracker(self) -> ProcessTracker:
        """
        Get the process tracker for this provider.

        Lazily creates a tracker on first access.
        Used to track background processes spawned during the session.

        Returns:
            ProcessTracker instance for this provider
        """
        if not hasattr(self, "_process_tracker"):
            self._process_tracker = ProcessTracker()
        return self._process_tracker

    async def __aenter__(self) -> "BaseProvider":
        """Async context manager entry."""
        return self

    async def __aexit__(
        self,
        exc_type: Optional[type[BaseException]],
        exc_val: Optional[BaseException],
        exc_tb: Any,
    ) -> None:
        """Async context manager exit - ensures cleanup."""
        await self.close()
