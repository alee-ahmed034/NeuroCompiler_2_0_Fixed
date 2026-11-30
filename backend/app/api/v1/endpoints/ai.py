"""FastAPI endpoint for grounded Gemini diagnostic explanations."""

import logging
from typing import Iterable

from fastapi import APIRouter, HTTPException, status

from app.core.config import settings
from app.schemas.ai import AIAnalyzeRequest, AIAnalyzeResponse
from app.schemas.vm import VMExecuteRequest
from app.services.ai_provider import (
    AIProviderRateLimitError,
    AIProviderResponseError,
    AIProviderTimeoutError,
    DiagnosticContext,
    MissingAIConfigurationError,
)
from app.services.ai_service import AIAnalysisService, create_ai_provider
from app.services.ai_fallback import generate_fallback_analysis
from app.api.v1.endpoints.vm import execute_program

router = APIRouter()
logger = logging.getLogger(__name__)

MAX_AUTHORITATIVE_DIAGNOSTICS = 20


def _error_detail(code: str, message: str, retryable: bool = False) -> dict:
    return {
        "success": False,
        "error": {
            "code": code,
            "message": message,
            "retryable": retryable,
        },
    }


def _raise_http_error(
    status_code: int,
    code: str,
    message: str,
    retryable: bool = False,
) -> None:
    raise HTTPException(
        status_code=status_code,
        detail=_error_detail(code, message, retryable),
    )


async def _authoritative_diagnostics(source_code: str) -> list[DiagnosticContext]:
    """Reuse the existing VM pipeline as the sole source of compiler diagnostics."""

    vm_request = VMExecuteRequest(
        source_code=source_code,
        optimization_level="O1",
        max_steps=100_000,
        trace_enabled=False,
        max_trace_steps=1000,
    )
    result = await execute_program(vm_request)
    if not hasattr(result, "diagnostics"):
        return []

    contexts: list[DiagnosticContext] = []
    diagnostics = result.diagnostics

    for item in diagnostics.lexical_errors:
        contexts.append(
            DiagnosticContext(
                stage="lexer",
                code=item.code,
                message=item.message,
                line=item.line,
                column=item.column,
                severity=item.severity if item.severity in ("error", "warning", "info") else "error",
                context=item.lexeme,
            )
        )
    for item in diagnostics.syntax_errors:
        contexts.append(
            DiagnosticContext(
                stage="parser",
                code=item.code,
                message=item.message,
                line=item.line,
                column=item.column,
                severity=item.severity if item.severity in ("error", "warning", "info") else "error",
                context=(
                    f"Found '{item.actual_token}', expected '{item.expected_token}'"
                    if item.actual_token or item.expected_token
                    else None
                ),
            )
        )
    for item in diagnostics.semantic_errors:
        contexts.append(
            DiagnosticContext(
                stage="semantic",
                code=item.code,
                message=item.message,
                line=item.line,
                column=item.column,
                severity=item.severity if item.severity in ("error", "warning", "info") else "error",
                context=item.context,
            )
        )
    for item in diagnostics.codegen_diagnostics:
        contexts.append(
            DiagnosticContext(
                stage="codegen",
                code=item.code,
                message=item.message,
                line=item.line,
                column=item.column,
                severity=item.severity if item.severity in ("error", "warning", "info") else "error",
                context=item.context,
            )
        )
    for item in diagnostics.runtime_diagnostics:
        contexts.append(
            DiagnosticContext(
                stage="runtime",
                code=item.code,
                message=item.message,
                line=item.line,
                column=item.column,
                severity=item.severity if item.severity in ("error", "warning", "info") else "error",
                context=item.context,
            )
        )

    return contexts[:MAX_AUTHORITATIVE_DIAGNOSTICS]


def _match_selected_diagnostics(
    request,
    authoritative: Iterable[DiagnosticContext],
) -> list[DiagnosticContext]:
    authoritative_list = list(authoritative)

    if not authoritative_list:
        _raise_http_error(
            status.HTTP_400_BAD_REQUEST,
            "NO_COMPILER_DIAGNOSTICS",
            "The submitted source has no compiler diagnostics to explain.",
        )

    if not request.diagnostic_references and not request.diagnostics:
        return authoritative_list

    selected: list[DiagnosticContext] = []

    if request.diagnostic_references:
        for reference in request.diagnostic_references:
            matches = [item for item in authoritative_list if item.code == reference]
            if not matches:
                _raise_http_error(
                    status.HTTP_400_BAD_REQUEST,
                    "INVALID_DIAGNOSTIC_REFERENCE",
                    "A requested diagnostic reference was not produced by this source.",
                )
            if matches[0] not in selected:
                selected.append(matches[0])
        return selected

    for selection in request.diagnostics:
        matches = [
            item
            for item in authoritative_list
            if item.code == selection.code
            and (selection.stage is None or item.stage == selection.stage)
            and (selection.line is None or item.line == selection.line)
            and (selection.column is None or item.column == selection.column)
        ]
        if not matches:
            _raise_http_error(
                status.HTTP_400_BAD_REQUEST,
                "INVALID_DIAGNOSTIC_SELECTION",
                "A requested diagnostic was not produced by this source.",
            )
        if matches[0] not in selected:
            selected.append(matches[0])

    return selected


@router.post(
    "/analyze",
    response_model=AIAnalyzeResponse,
    summary="Explain compiler diagnostics with Gemini",
    description="Recompiles the source using NeuroCompiler, verifies diagnostic references, and asks Gemini for a grounded explanation.",
)
async def analyze_diagnostics(request: AIAnalyzeRequest) -> AIAnalyzeResponse:
    """Return an AI explanation only for diagnostics verified against source code."""

    authoritative = await _authoritative_diagnostics(request.source_code)
    selected = _match_selected_diagnostics(request, authoritative)

    is_fallback = False
    try:
        provider = create_ai_provider(settings)
        service = AIAnalysisService(
            provider=provider,
            timeout_seconds=settings.AI_REQUEST_TIMEOUT,
        )
        result = service.analyze(request.source_code, selected)
    except MissingAIConfigurationError as exc:
        if request.allow_offline_fallback and selected:
            logger.info("External AI provider not configured. Using pedagogical compiler fallback.")
            result = generate_fallback_analysis(request.source_code, selected[0])
            is_fallback = True
        else:
            _raise_http_error(
                status.HTTP_503_SERVICE_UNAVAILABLE,
                "AI_NOT_CONFIGURED",
                "AI provider is not configured. Add GEMINI_API_KEY to your environment or backend/.env file.",
                retryable=True,
            )
    except (AIProviderTimeoutError, AIProviderRateLimitError, AIProviderResponseError) as exc:
        if request.allow_offline_fallback and selected:
            logger.info(f"AI provider failed ({type(exc).__name__}). Falling back to internal diagnostic catalog.")
            result = generate_fallback_analysis(request.source_code, selected[0])
            is_fallback = True
        elif isinstance(exc, AIProviderTimeoutError):
            _raise_http_error(
                status.HTTP_504_GATEWAY_TIMEOUT,
                "AI_TIMEOUT",
                "The AI provider did not respond in time.",
                retryable=True,
            )
        elif isinstance(exc, AIProviderRateLimitError):
            _raise_http_error(
                status.HTTP_429_TOO_MANY_REQUESTS,
                "AI_RATE_LIMITED",
                "The AI provider rate limit was reached.",
                retryable=True,
            )
        else:
            _raise_http_error(
                status.HTTP_502_BAD_GATEWAY,
                "AI_PROVIDER_ERROR",
                "The AI provider returned an unusable response.",
                retryable=exc.retryable,
            )
    except Exception:
        logger.exception("Unexpected AI analysis failure")
        if request.allow_offline_fallback and selected:
            result = generate_fallback_analysis(request.source_code, selected[0])
            is_fallback = True
        else:
            _raise_http_error(
                status.HTTP_502_BAD_GATEWAY,
                "AI_PROVIDER_ERROR",
                "The AI provider request failed.",
                retryable=True,
            )

    suggested_code = result.suggested_code if request.include_suggested_fix else None
    return AIAnalyzeResponse(
        success=True,
        explanation=result.explanation,
        why=result.why,
        suggested_fix=result.suggested_fix,
        suggested_code=suggested_code,
        confidence=result.confidence,
        diagnostic_references=result.diagnostic_references,
        provider="compiler-fallback" if is_fallback else "gemini",
        is_fallback=is_fallback,
    )
