"""Semantic Analysis API Endpoints for NeuroLang source code."""

import time
from fastapi import APIRouter, HTTPException, status
from app.compiler.lexer import Lexer
from app.compiler.parser import Parser
from app.compiler.semantic import SemanticAnalyzer
from app.schemas.parser import SyntaxErrorResponse
from app.schemas.semantic import (
    SemanticAnalyzeRequest,
    SemanticAnalyzeResponse,
    SemanticErrorResponse,
    SymbolTableResponse,
    SymbolResponse,
    ScopeResponse,
    SemanticStats,
)

router = APIRouter()


@router.post(
    "/analyze",
    response_model=SemanticAnalyzeResponse,
    summary="Perform Semantic Analysis & Type Checking",
    description="Parses NeuroLang source code into an AST, conducts symbol resolution, scope management, and type checking, returning diagnostics and the symbol table.",
)
async def analyze_semantics(request: SemanticAnalyzeRequest) -> SemanticAnalyzeResponse:
    """Analyze NeuroLang source code for semantic consistency, type correctness, and scope validity."""
    source = request.source_code
    t0 = time.perf_counter()

    try:
        # Step 1: Lexical analysis
        lexer = Lexer(source)
        tokens, lexical_errors = lexer.tokenize()

        if lexical_errors:
            syntax_diag = [
                SyntaxErrorResponse(
                    code=le.code,
                    message=f"[Lexical] {le.message}",
                    line=le.line,
                    column=le.column,
                    actual_token=le.lexeme,
                    expected_token=None,
                    start_offset=le.start_offset,
                    end_offset=le.end_offset,
                    severity=le.severity,
                )
                for le in lexical_errors
            ]
            elapsed_ms = round((time.perf_counter() - t0) * 1000, 2)
            return SemanticAnalyzeResponse(
                success=False,
                syntax_errors=syntax_diag,
                semantic_errors=[],
                symbol_table=SymbolTableResponse(scopes=[], symbols=[]),
                stats=SemanticStats(
                    symbols_count=0,
                    scopes_count=0,
                    syntax_errors_count=len(syntax_diag),
                    semantic_errors_count=0,
                    analysis_time_ms=elapsed_ms,
                ),
            )

        # Step 2: Syntactic analysis
        parser = Parser(tokens)
        program_ast, syntax_errors = parser.parse()

        if syntax_errors:
            syntax_diag = [
                SyntaxErrorResponse(
                    code=se.code,
                    message=se.message,
                    line=se.line,
                    column=se.column,
                    actual_token=se.actual_token,
                    expected_token=se.expected_token,
                    start_offset=se.start_offset,
                    end_offset=se.end_offset,
                    severity=se.severity,
                )
                for se in syntax_errors
            ]
            elapsed_ms = round((time.perf_counter() - t0) * 1000, 2)
            return SemanticAnalyzeResponse(
                success=False,
                syntax_errors=syntax_diag,
                semantic_errors=[],
                symbol_table=SymbolTableResponse(scopes=[], symbols=[]),
                stats=SemanticStats(
                    symbols_count=0,
                    scopes_count=0,
                    syntax_errors_count=len(syntax_diag),
                    semantic_errors_count=0,
                    analysis_time_ms=elapsed_ms,
                ),
            )

        # Step 3: Semantic analysis & type checking
        analyzer = SemanticAnalyzer(
            program_ast,
            project_files=request.project_files,
            current_file=request.current_file,
        )
        semantic_errors = analyzer.analyze()
        symbol_table = analyzer.symbol_table

        # Serialize symbol table
        st_data = symbol_table.to_dict()
        scopes_resp = [
            ScopeResponse(
                scope_id=s["scope_id"],
                name=s["name"],
                parent_id=s["parent_id"],
                symbols=s["symbols"],
            )
            for s in st_data["scopes"]
        ]
        symbols_resp = [
            SymbolResponse(
                name=sym["name"],
                symbol_type=sym["symbol_type"],
                kind=sym["kind"],
                line=sym["line"],
                column=sym["column"],
                start_offset=sym["start_offset"],
                end_offset=sym["end_offset"],
                scope_id=sym["scope_id"],
                scope_name=sym["scope_name"],
                is_initialized=sym.get("is_initialized", False),
                parameters=sym.get("parameters"),
                return_type=sym.get("return_type"),
            )
            for sym in st_data["symbols"]
        ]

        # Convert semantic errors to response schema
        sem_errors_resp = [
            SemanticErrorResponse(
                code=se.code,
                message=se.message,
                line=se.line,
                column=se.column,
                start_offset=se.start_offset,
                end_offset=se.end_offset,
                severity=se.severity,
                context=se.context,
            )
            for se in semantic_errors
        ]

        elapsed_ms = round((time.perf_counter() - t0) * 1000, 2)

        return SemanticAnalyzeResponse(
            success=not any(se.severity == "error" for se in sem_errors_resp),
            syntax_errors=[],
            semantic_errors=sem_errors_resp,
            symbol_table=SymbolTableResponse(scopes=scopes_resp, symbols=symbols_resp),
            stats=SemanticStats(
                symbols_count=len(symbols_resp),
                scopes_count=len(scopes_resp),
                syntax_errors_count=0,
                semantic_errors_count=len(sem_errors_resp),
                analysis_time_ms=elapsed_ms,
            ),
        )
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Semantic analysis failed unexpectedly: {str(exc)}",
        )
