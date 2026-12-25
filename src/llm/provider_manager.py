"""Provider selection and automatic fallback."""

from src.llm.base_provider import (
    AuthenticationError,
    BaseProvider,
    TemporaryProviderError,
)
from src.utils.logger import get_logger


class ProviderManager:
    def __init__(self, primary: BaseProvider, fallback: BaseProvider):
        self.primary = primary
        self.fallback = fallback
        self.logger = get_logger(__name__)

    def generate(self, prompt: str, system_prompt: str) -> tuple[str, str]:
        if not self.primary.is_configured():
            if not self.fallback.is_configured():
                raise AuthenticationError(
                    "No AI provider is configured. Add GROQ_API_KEY or "
                    "OPENROUTER_API_KEY to .env or Streamlit secrets."
                )
            self.logger.warning(
                "Primary provider is not configured; using fallback"
            )
            return self._generate_with_fallback(prompt, system_prompt)

        try:
            return self.primary.generate(prompt, system_prompt), self.primary.name
        except AuthenticationError:
            raise
        except TemporaryProviderError:
            self.logger.warning("Primary provider unavailable; using fallback")
            return self._generate_with_fallback(prompt, system_prompt)

    def _generate_with_fallback(
        self, prompt: str, system_prompt: str
    ) -> tuple[str, str]:
        if not self.fallback.is_configured():
            raise AuthenticationError(
                "Fallback provider is not configured. Add OPENROUTER_API_KEY "
                "to .env or Streamlit secrets."
            )
        try:
            return self.fallback.generate(prompt, system_prompt), self.fallback.name
        except AuthenticationError as fallback_error:
            raise AuthenticationError(
                "Fallback provider authentication failed"
            ) from fallback_error
        except TemporaryProviderError as fallback_error:
            raise TemporaryProviderError(
                "Both AI providers are temporarily unavailable"
            ) from fallback_error

