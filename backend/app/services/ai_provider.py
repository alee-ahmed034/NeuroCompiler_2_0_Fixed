"""Provider-neutral types and exceptions for the NeuroCompiler AI foundation."""

from dataclasses import dataclass
from typing import List, Literal, Protocol

from pydantic import BaseModel, ConfigDict, Field


class DiagnosticContext(BaseModel):
    """Compiler-provided diagnostic data supplied to an AI provider."""

    model_config = ConfigDict(extra="forbid", strict=True)

    stage: Literal["lexer", "parser", "semantic", "codegen", "runtime"]
    code: str = Field(min_length=1)
    message: str = Field(min_length=1)
    line: int | None = Field(default=None, ge=1)
    column: int | None = Field(default=None, ge=1)
    severity: Literal["error", "warning", "info"] = "error"
    context: str | None = None


class AIAnalysisResult(BaseModel):
    """Strictly validated structured result returned by the internal AI service."""

    model_config = ConfigDict(extra="forbid", strict=True)

    explanation: str = Field(min_length=1)
    why: str = Field(min_length=1)
    suggested_fix: str = Field(min_length=1)
    suggested_code: str | None = None
    confidence: Literal["low", "medium", "high"]
    diagnostic_references: List[str] = Field(default_factory=list)


@dataclass(frozen=True)
class AIAnalysisRequest:
    """Internal request passed to the provider-neutral AI service."""

    source_code: str
    diagnostics: List[DiagnosticContext]


class AIProvider(Protocol):
    """Provider interface that Gemini and future providers must implement."""

    def generate(self, prompt: str, timeout_seconds: float) -> str:
        """Generate provider text for a fully constructed prompt."""


class AIProviderError(Exception):
    """Base provider error; safe messages must not include API keys or source text."""

    def __init__(self, message: str, *, retryable: bool = False) -> None:
        super().__init__(message)
        self.retryable = retryable


class MissingAIConfigurationError(AIProviderError):
    """Raised when AI provider configuration is incomplete."""


class AIProviderTimeoutError(AIProviderError):
    """Raised when the provider does not respond before the configured timeout."""


class AIProviderRateLimitError(AIProviderError):
    """Raised when the provider rejects a request for rate-limit reasons."""


class AIProviderResponseError(AIProviderError):
    """Raised when a provider response is missing or structurally invalid."""
