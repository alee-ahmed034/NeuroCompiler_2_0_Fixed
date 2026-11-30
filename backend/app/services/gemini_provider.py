"""Google Gemini SDK adapter for NeuroCompiler."""

import asyncio
import logging
import socket

from app.services.ai_provider import (
    AIProviderRateLimitError,
    AIProviderResponseError,
    AIProviderTimeoutError,
    MissingAIConfigurationError,
)

logger = logging.getLogger(__name__)


class GeminiProvider:
    """Gemini implementation isolated behind the AIProvider protocol."""

    def __init__(
        self,
        api_key: str,
        model: str,
        *,
        client_factory=None,
    ) -> None:
        if not api_key:
            raise MissingAIConfigurationError("GEMINI_API_KEY is not configured.")
        if not model:
            raise MissingAIConfigurationError("GEMINI_MODEL is not configured.")

        self.api_key = api_key
        self.model = model
        self._client_factory = client_factory
        self._client = None

    def _get_client(self):
        if self._client is None:
            try:
                from google import genai

                factory = self._client_factory or (lambda: genai.Client(api_key=self.api_key))
                self._client = factory()
            except (ImportError, ValueError) as exc:
                raise MissingAIConfigurationError(
                    "Gemini SDK configuration is unavailable."
                ) from exc
        return self._client

    def generate(self, prompt: str, timeout_seconds: float) -> str:
        client = self._get_client()
        try:
            timeout_ms = max(1, int(timeout_seconds * 1000))
            response = client.models.generate_content(
                model=self.model,
                contents=prompt,
                config={
                    "response_mime_type": "application/json",
                    "http_options": {"timeout": timeout_ms},
                },
            )
        except (TimeoutError, asyncio.TimeoutError, socket.timeout) as exc:
            raise AIProviderTimeoutError(
                "Gemini request timed out.",
                retryable=True,
            ) from exc
        except Exception as exc:
            status_code = getattr(exc, "status_code", None)
            code = getattr(exc, "code", None)
            text = str(exc)
            if status_code == 429 or code == 429 or "429" in text:
                raise AIProviderRateLimitError(
                    "Gemini rate limit exceeded.",
                    retryable=True,
                ) from exc
            if status_code in (500, 502, 503, 504) or code in (500, 502, 503, 504):
                raise AIProviderResponseError(
                    "Gemini provider returned a server error.",
                    retryable=True,
                ) from exc
            raise AIProviderResponseError(
                "Gemini provider request failed.",
                retryable=False,
            ) from exc

        text = getattr(response, "text", None)
        if not isinstance(text, str) or not text.strip():
            raise AIProviderResponseError(
                "Gemini returned an empty response.",
                retryable=True,
            )
        return text
