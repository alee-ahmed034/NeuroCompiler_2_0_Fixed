"""Internal provider-neutral service for AI diagnostic explanations."""

import json
import logging
from typing import Iterable, Sequence

from pydantic import ValidationError

from app.core.config import Settings
from app.services.ai_provider import (
    AIAnalysisResult,
    AIProvider,
    AIProviderResponseError,
    DiagnosticContext,
    MissingAIConfigurationError,
)
from app.services.ai_prompts import build_diagnostic_prompt

logger = logging.getLogger(__name__)


class AIAnalysisService:
    """Build prompts, invoke a provider, and strictly validate its response."""

    def __init__(self, provider: AIProvider, timeout_seconds: float) -> None:
        if timeout_seconds <= 0:
            timeout_seconds = 15.0
        self.provider = provider
        self.timeout_seconds = timeout_seconds

    def analyze(
        self,
        source_code: str,
        diagnostics: Sequence[DiagnosticContext] | Iterable[DiagnosticContext],
    ) -> AIAnalysisResult:
        original_source = source_code
        normalized_diagnostics = [
            diagnostic if isinstance(diagnostic, DiagnosticContext)
            else DiagnosticContext.model_validate(diagnostic)
            for diagnostic in diagnostics
        ]

        prompt = build_diagnostic_prompt(source_code, normalized_diagnostics)

        if source_code != original_source:
            raise RuntimeError("Source code was unexpectedly modified.")

        try:
            response_text = self.provider.generate(prompt, self.timeout_seconds)
            parsed = self._extract_json_object(response_text)
            result = AIAnalysisResult.model_validate(parsed)
        except AIProviderResponseError:
            raise
        except ValidationError as exc:
            logger.warning("AI provider returned invalid structured response.")
            raise AIProviderResponseError(
                "AI provider returned an invalid structured response.",
                retryable=True,
            ) from exc
        except (json.JSONDecodeError, TypeError) as exc:
            logger.warning("AI provider returned malformed JSON.")
            raise AIProviderResponseError(
                "AI provider returned malformed JSON.",
                retryable=True,
            ) from exc

        allowed_codes = {diagnostic.code for diagnostic in normalized_diagnostics}
        unknown_references = [
            code for code in result.diagnostic_references if code not in allowed_codes
        ]
        if unknown_references:
            raise AIProviderResponseError(
                "AI provider referenced diagnostics not supplied by the compiler.",
                retryable=True,
            )

        if source_code != original_source:
            raise RuntimeError("Source code was unexpectedly modified.")

        return result

    @staticmethod
    def _extract_json_object(response_text: str) -> dict:
        if not isinstance(response_text, str):
            raise AIProviderResponseError(
                "AI provider returned a non-text response.",
                retryable=True,
            )

        text = response_text.strip()
        if text.startswith("```"):
            lines = text.splitlines()
            if lines:
                lines = lines[1:]
            if lines and lines[-1].strip() == "```":
                lines = lines[:-1]
            text = "\n".join(lines).strip()

        parsed = json.loads(text)
        if not isinstance(parsed, dict):
            raise AIProviderResponseError(
                "AI provider response is not a JSON object.",
                retryable=True,
            )
        return parsed


def create_ai_provider(settings: Settings):
    """Create the configured provider without exposing provider selection to callers."""

    provider_name = settings.AI_PROVIDER.strip().lower()
    if provider_name != "gemini":
        raise MissingAIConfigurationError(
            f"Unsupported AI provider: {provider_name}",
        )

    from app.services.gemini_provider import GeminiProvider

    return GeminiProvider(
        api_key=settings.GEMINI_API_KEY,
        model=settings.GEMINI_MODEL,
    )
