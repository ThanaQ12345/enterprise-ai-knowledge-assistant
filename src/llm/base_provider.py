"""Common LLM provider interface and errors."""

from abc import ABC, abstractmethod


class ProviderError(RuntimeError):
    pass


class AuthenticationError(ProviderError):
    pass


class TemporaryProviderError(ProviderError):
    pass


class BaseProvider(ABC):
    name: str

    @abstractmethod
    def generate(self, prompt: str, system_prompt: str) -> str:
        """Generate a completion."""

    @abstractmethod
    def is_configured(self) -> bool:
        """Return whether credentials are available."""

