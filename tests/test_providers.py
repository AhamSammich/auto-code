"""
Provider Tests
==============

Tests for the provider abstraction layer.
"""

import os
import pytest
from pathlib import Path
from unittest.mock import patch

from autonomous_coding.providers import (
    AVAILABLE_PROVIDERS,
    DEFAULT_PROVIDER,
    get_default_provider_name,
    get_provider,
)
from autonomous_coding.providers.base import BaseProvider
from autonomous_coding.providers.claude import ClaudeProvider
from autonomous_coding.providers.google import GoogleProvider


class TestProviderFactory:
    """Tests for the provider factory functions."""

    def test_available_providers(self):
        """AVAILABLE_PROVIDERS should contain expected providers."""
        assert "claude" in AVAILABLE_PROVIDERS
        assert "google" in AVAILABLE_PROVIDERS
        assert len(AVAILABLE_PROVIDERS) == 2

    def test_default_provider(self):
        """DEFAULT_PROVIDER should be 'claude'."""
        assert DEFAULT_PROVIDER == "claude"

    def test_get_default_provider_name_without_env(self):
        """get_default_provider_name returns 'claude' when env not set."""
        with patch.dict(os.environ, {}, clear=True):
            # Remove AUTO_CODE_DEFAULT_PROVIDER if it exists
            os.environ.pop("AUTO_CODE_DEFAULT_PROVIDER", None)
            assert get_default_provider_name() == "claude"

    def test_get_default_provider_name_with_env(self):
        """get_default_provider_name returns env value when set."""
        with patch.dict(os.environ, {"AUTO_CODE_DEFAULT_PROVIDER": "google"}):
            assert get_default_provider_name() == "google"

    def test_get_provider_claude(self):
        """get_provider('claude') returns ClaudeProvider class."""
        provider_class = get_provider("claude")
        assert provider_class is ClaudeProvider

    def test_get_provider_google(self):
        """get_provider('google') returns GoogleProvider class."""
        provider_class = get_provider("google")
        assert provider_class is GoogleProvider

    def test_get_provider_invalid(self):
        """get_provider raises ValueError for unknown provider."""
        with pytest.raises(ValueError) as exc_info:
            get_provider("unknown")
        assert "Unknown provider: unknown" in str(exc_info.value)
        assert "Available:" in str(exc_info.value)


class TestBaseProvider:
    """Tests for the BaseProvider abstract class."""

    def test_base_provider_is_abstract(self):
        """BaseProvider cannot be instantiated directly."""
        with pytest.raises(TypeError):
            BaseProvider()

    def test_base_provider_subclass_requirements(self):
        """Subclasses must implement all abstract methods."""
        # This is implicitly tested by ClaudeProvider and GoogleProvider
        # existing and being instantiable
        assert issubclass(ClaudeProvider, BaseProvider)
        assert issubclass(GoogleProvider, BaseProvider)


class TestClaudeProvider:
    """Tests for the ClaudeProvider class."""

    def test_name(self):
        """ClaudeProvider.name should be 'claude'."""
        provider = ClaudeProvider()
        assert provider.name == "claude"

    def test_default_model(self):
        """ClaudeProvider.default_model should be set."""
        provider = ClaudeProvider()
        assert provider.default_model == "claude-sonnet-4-5-20250929"

    def test_supported_features(self):
        """ClaudeProvider should support expected features."""
        provider = ClaudeProvider()
        features = provider.supported_features
        assert "mcp" in features
        assert "tool_use" in features
        assert "streaming" in features
        assert "security_hooks" in features

    def test_supports_feature(self):
        """supports_feature() returns correct values."""
        provider = ClaudeProvider()
        assert provider.supports_feature("mcp") is True
        assert provider.supports_feature("tool_use") is True
        assert provider.supports_feature("nonexistent") is False

    def test_mode_greenfield(self):
        """ClaudeProvider accepts greenfield mode."""
        provider = ClaudeProvider(mode="greenfield")
        assert provider._mode == "greenfield"

    def test_mode_extend(self):
        """ClaudeProvider accepts extend mode."""
        provider = ClaudeProvider(mode="extend")
        assert provider._mode == "extend"

    def test_validate_auth_missing(self):
        """validate_auth raises ValueError when no credentials."""
        provider = ClaudeProvider()
        with patch.dict(os.environ, {}, clear=True):
            os.environ.pop("ANTHROPIC_API_KEY", None)
            os.environ.pop("CLAUDE_CODE_OAUTH_TOKEN", None)
            with pytest.raises(ValueError) as exc_info:
                provider.validate_auth()
            assert "No authentication found" in str(exc_info.value)
            assert "ANTHROPIC_API_KEY" in str(exc_info.value)

    def test_validate_auth_with_api_key(self):
        """validate_auth succeeds with ANTHROPIC_API_KEY."""
        provider = ClaudeProvider()
        with patch.dict(os.environ, {"ANTHROPIC_API_KEY": "test-key"}):
            assert provider.validate_auth() is True

    def test_validate_auth_with_oauth_token(self):
        """validate_auth succeeds with CLAUDE_CODE_OAUTH_TOKEN."""
        provider = ClaudeProvider()
        with patch.dict(os.environ, {"CLAUDE_CODE_OAUTH_TOKEN": "test-token"}):
            assert provider.validate_auth() is True


class TestGoogleProvider:
    """Tests for the GoogleProvider class."""

    def test_name(self):
        """GoogleProvider.name should be 'google'."""
        provider = GoogleProvider()
        assert provider.name == "google"

    def test_default_model(self):
        """GoogleProvider.default_model should be set."""
        provider = GoogleProvider()
        assert provider.default_model == "gemini-3-flash-preview"

    def test_supported_features(self):
        """GoogleProvider should support expected features."""
        provider = GoogleProvider()
        features = provider.supported_features
        assert "mcp" in features
        assert "tool_use" in features
        assert "streaming" in features

    def test_supports_feature(self):
        """supports_feature() returns correct values."""
        provider = GoogleProvider()
        assert provider.supports_feature("mcp") is True
        assert provider.supports_feature("tool_use") is True
        assert provider.supports_feature("nonexistent") is False

    def test_mode_greenfield(self):
        """GoogleProvider accepts greenfield mode."""
        provider = GoogleProvider(mode="greenfield")
        assert provider._mode == "greenfield"

    def test_mode_extend(self):
        """GoogleProvider accepts extend mode."""
        provider = GoogleProvider(mode="extend")
        assert provider._mode == "extend"

    def test_validate_auth_missing(self):
        """validate_auth raises ValueError when no credentials."""
        provider = GoogleProvider()
        with patch.dict(os.environ, {}, clear=True):
            os.environ.pop("GOOGLE_API_KEY", None)
            with pytest.raises(ValueError) as exc_info:
                provider.validate_auth()
            assert "No authentication found" in str(exc_info.value)
            assert "GOOGLE_API_KEY" in str(exc_info.value)

    def test_validate_auth_with_api_key(self):
        """validate_auth succeeds with GOOGLE_API_KEY."""
        provider = GoogleProvider()
        with patch.dict(os.environ, {"GOOGLE_API_KEY": "test-key"}):
            assert provider.validate_auth() is True


class TestProviderRuntimeChecks:
    """Tests for provider runtime behavior."""

    @pytest.mark.asyncio
    async def test_claude_run_without_session_raises(self):
        """ClaudeProvider.run() raises RuntimeError without session."""
        provider = ClaudeProvider()
        with pytest.raises(RuntimeError) as exc_info:
            async for _ in provider.run("test"):
                pass
        assert "create_session()" in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_google_run_without_session_raises(self):
        """GoogleProvider.run() raises RuntimeError without session."""
        provider = GoogleProvider()
        with pytest.raises(RuntimeError) as exc_info:
            async for _ in provider.run("test"):
                pass
        assert "create_session()" in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_claude_close_is_safe(self):
        """ClaudeProvider.close() is safe to call without session."""
        provider = ClaudeProvider()
        await provider.close()  # Should not raise

    @pytest.mark.asyncio
    async def test_google_close_is_safe(self):
        """GoogleProvider.close() is safe to call without session."""
        provider = GoogleProvider()
        await provider.close()  # Should not raise
