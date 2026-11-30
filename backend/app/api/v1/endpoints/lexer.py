"""Lexer API Endpoints for NeuroLang source code tokenization."""

import re
from fastapi import APIRouter, HTTPException, status
from app.compiler.lexer import Lexer
from app.schemas.lexer import (
    LexerAnalyzeRequest,
    LexerAnalyzeResponse,
    TokenResponse,
    LexicalErrorResponse,
    SourceStats,
)

router = APIRouter()


@router.post(
    "/analyze",
    response_model=LexerAnalyzeResponse,
    summary="Tokenize NeuroLang Source Code",
    description="Performs lexical analysis on provided NeuroLang source code, returning structured tokens and diagnostics.",
)
async def analyze_tokens(request: LexerAnalyzeRequest) -> LexerAnalyzeResponse:
    """Scan and tokenize NeuroLang source code character-by-character."""
    source = request.source_code

    try:
        lexer = Lexer(source)
        tokens, errors = lexer.tokenize()

        # Compute source statistics
        lines = source.count("\n") + 1 if source else 0
        total_chars = len(source)
        non_ws_chars = len(re.sub(r"\s+", "", source))

        stats = SourceStats(
            total_lines=lines,
            total_characters=total_chars,
            non_whitespace_characters=non_ws_chars,
        )

        token_responses = [
            TokenResponse(
                type=t.type.value,
                category=t.category.value,
                lexeme=t.lexeme,
                line=t.line,
                column=t.column,
                start_offset=t.start_offset,
                end_offset=t.end_offset,
                literal_value=t.literal_value,
            )
            for t in tokens
        ]

        error_responses = [
            LexicalErrorResponse(
                code=e.code,
                message=e.message,
                line=e.line,
                column=e.column,
                lexeme=e.lexeme,
                start_offset=e.start_offset,
                end_offset=e.end_offset,
                severity=e.severity,
            )
            for e in errors
        ]

        return LexerAnalyzeResponse(
            success=len(errors) == 0,
            tokens=token_responses,
            token_count=len(token_responses),
            errors=error_responses,
            error_count=len(error_responses),
            source_stats=stats,
        )
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Lexical analysis failed unexpectedly: {str(exc)}",
        )
