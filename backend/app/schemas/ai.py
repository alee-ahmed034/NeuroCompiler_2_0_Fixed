"""Pydantic schemas for the NeuroCompiler AI analysis API."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.services.ai_provider import AIAnalysisResult


class AIRequestedDiagnostic(BaseModel):
    """Optional frontend diagnostic selection matched against compiler output."""

    model_config = ConfigDict(extra="forbid", strict=True)

    code: str = Field(min_length=1, max_length=32)
    stage: Literal["lexer", "parser", "semantic", "codegen", "runtime"] | None = None
    line: int | None = Field(default=None, ge=1)
    column: int | None = Field(default=None, ge=1)


class AIAnalyzeRequest(BaseModel):
    """Request for explaining diagnostics verified against the submitted source."""

    model_config = ConfigDict(extra="forbid", strict=True)

    source_code: str = Field(min_length=1, max_length=20_000)
    diagnostic_references: list[str] = Field(default_factory=list, max_length=10)
    diagnostics: list[AIRequestedDiagnostic] = Field(default_factory=list, max_length=10)
    request_type: Literal["explanation"] = "explanation"
    include_suggested_fix: bool = True
    allow_offline_fallback: bool = False

    @model_validator(mode="after")
    def validate_selection(self):
        if not self.source_code.strip():
            raise ValueError("source_code must not be empty")
        if self.diagnostic_references and self.diagnostics:
            raise ValueError(
                "Use either diagnostic_references or diagnostics, not both"
            )
        if len(set(self.diagnostic_references)) != len(self.diagnostic_references):
            raise ValueError("diagnostic_references must not contain duplicates")
        return self


class AIAnalyzeResponse(AIAnalysisResult):
    """External response for a successful trusted-diagnostic analysis."""

    success: bool = True
    provider: str = "gemini"
    is_fallback: bool = False
