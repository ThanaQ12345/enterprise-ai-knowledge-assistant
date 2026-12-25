"""OpenRouter OpenAI-compatible provider."""

import time

from openai import APIConnectionError, APIStatusError, OpenAI, RateLimitError
from openai import AuthenticationError as OpenAIAuthError

from src.llm.base_provider import (
    AuthenticationError,
    BaseProvider,
    TemporaryProviderError,
)
from src.utils.logger import get_logger


class OpenRouterProvider(BaseProvider):
    name = "OpenRouter"

    def __init__(
        self,
        api_key: str,
        model: str,
        timeout: float = 30,
        max_retries: int = 2,
        client: OpenAI | None = None,
    ):
        self.api_key = api_key
        self.model = model
        self.timeout = timeout
        self.max_retries = max_retries
        self.client = client or (
            OpenAI(
                api_key=api_key,
                base_url="https://openrouter.ai/api/v1",
                default_headers={
                    "HTTP-Referer": "https://github.com/",
                    "X-Title": "Enterprise AI Knowledge Assistant",
                },
            )
            if api_key
            else None
        )
        self.logger = get_logger(__name__)

    def is_configured(self) -> bool:
        return bool(self.api_key and self.client)

    def generate(self, prompt: str, system_prompt: str) -> str:
        if not self.is_configured():
            raise AuthenticationError("OpenRouter API key is not configured")
        for attempt in range(self.max_retries + 1):
            try:
                response = self.client.chat.completions.create(
                    model=self.model,
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": prompt},
                    ],
                    timeout=self.timeout,
                    temperature=0.2,
                )
                content = response.choices[0].message.content
                if not content:
                    raise TemporaryProviderError(
                        "OpenRouter returned an empty response"
                    )
                return content
            except OpenAIAuthError as exc:
                raise AuthenticationError("OpenRouter authentication failed") from exc
            except (RateLimitError, APIConnectionError, APIStatusError) as exc:
                if attempt >= self.max_retries:
                    raise TemporaryProviderError(
                        "OpenRouter is temporarily unavailable"
                    ) from exc
                delay = 2**attempt
                self.logger.warning("OpenRouter retry in %s seconds", delay)
                time.sleep(delay)

