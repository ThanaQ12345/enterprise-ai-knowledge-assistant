"""LLM provider selection and fallback tests."""

from types import SimpleNamespace

import pytest

from src.llm.base_provider import AuthenticationError, TemporaryProviderError
from src.llm.groq_provider import GroqProvider
from src.llm.provider_manager import ProviderManager


class FakeProvider:
    def __init__(
        self,
        name: str,
        result=None,
        error=None,
        configured: bool = True,
    ):
        self.name = name
        self.result = result
        self.error = error
        self.configured = configured

    def generate(self, prompt, system_prompt):
        if self.error:
            raise self.error
        return self.result

    def is_configured(self):
        return self.configured


def test_provider_manager_falls_back() -> None:
    manager = ProviderManager(
        FakeProvider("Groq", error=TemporaryProviderError("down")),
        FakeProvider("OpenRouter", result="fallback answer"),
    )
    assert manager.generate("question", "system") == ("fallback answer", "OpenRouter")


def test_provider_manager_does_not_fallback_authentication() -> None:
    manager = ProviderManager(
        FakeProvider("Groq", error=AuthenticationError("bad key")),
        FakeProvider("OpenRouter", result="fallback"),
    )
    with pytest.raises(AuthenticationError):
        manager.generate("question", "system")


def test_provider_manager_uses_fallback_when_primary_unconfigured() -> None:
    manager = ProviderManager(
        FakeProvider("Groq", configured=False),
        FakeProvider("OpenRouter", result="fallback answer"),
    )
    assert manager.generate("question", "system") == ("fallback answer", "OpenRouter")


def test_provider_manager_reports_no_configured_provider() -> None:
    manager = ProviderManager(
        FakeProvider("Groq", configured=False),
        FakeProvider("OpenRouter", configured=False),
    )
    with pytest.raises(AuthenticationError, match="No AI provider"):
        manager.generate("question", "system")


def test_groq_provider_generates_with_mock_client() -> None:
    response = SimpleNamespace(
        choices=[SimpleNamespace(message=SimpleNamespace(content="answer"))]
    )
    client = SimpleNamespace(
        chat=SimpleNamespace(
            completions=SimpleNamespace(create=lambda **kwargs: response)
        )
    )
    provider = GroqProvider("key", "model", client=client)
    assert provider.generate("question", "system") == "answer"

