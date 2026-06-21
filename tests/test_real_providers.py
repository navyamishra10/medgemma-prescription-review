"""Unit tests for real-model providers.

These tests run without real credentials — they verify only the
constructor's guard clauses and class-level metadata. No network
calls are made.
"""
from __future__ import annotations
from unittest.mock import MagicMock, patch
import pytest

from app.schema import RuntimeMode


# ---------------------------------------------------------------------------
# GoogleGemmaProvider
# ---------------------------------------------------------------------------

class TestGoogleGemmaProvider:
    def test_runtime_attribute(self):
        from app.providers.google_gemma_provider import GoogleGemmaProvider
        assert GoogleGemmaProvider.runtime == RuntimeMode.hosted

    def test_missing_key_raises(self, monkeypatch):
        monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
        from app.providers.google_gemma_provider import GoogleGemmaProvider
        with pytest.raises(ValueError, match="GOOGLE_API_KEY"):
            GoogleGemmaProvider()

    def test_key_param_accepted(self, monkeypatch):
        monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
        # genai.Client imported lazily inside __init__ — patch at call site
        with patch("google.genai.Client", return_value=MagicMock()):
            from app.providers.google_gemma_provider import GoogleGemmaProvider
            p = GoogleGemmaProvider(api_key="fake-key")
        assert p.api_key == "fake-key"

    def test_key_env_accepted(self, monkeypatch):
        monkeypatch.setenv("GOOGLE_API_KEY", "fake-env-key")
        with patch("google.genai.Client", return_value=MagicMock()):
            from app.providers.google_gemma_provider import GoogleGemmaProvider
            p = GoogleGemmaProvider()
        assert p.api_key == "fake-env-key"

    def test_supports_vision_defaults_false(self, monkeypatch):
        monkeypatch.setenv("GOOGLE_API_KEY", "fake-key")
        with patch("google.genai.Client", return_value=MagicMock()):
            from app.providers.google_gemma_provider import GoogleGemmaProvider
            p = GoogleGemmaProvider()
        assert p.supports_vision is False
