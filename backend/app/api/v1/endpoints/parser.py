"""Parser API Endpoints for NeuroLang source code parsing into an AST."""

from fastapi import APIRouter, HTTPException, status
from app.compiler.lexer import Lexer
from app.compiler.parser import Parser, count_nodes
from app.schemas.parser import (
    ParserParseRequest,
    ParserParseResponse,
    SyntaxErrorResponse,
    ParserStats,
)

router = APIRouter()


@router.post(
    "/parse",
    response_model=ParserParseResponse,
    summary="Parse NeuroLang Source Code into AST",
    description="Consumes Lexer tokens and parses source code into an Abstract Syntax Tree (AST), returning the tree and diagnostics.",
)
async def parse_source_code(request: ParserParseRequest) -> ParserParseResponse:
    """Tokenize and parse NeuroLang source code into a structured AST."""
    source = request.source_code

    try:
        # Step 1: Lexical analysis
        lexer = Lexer(source)
        tokens, lexical_errors = lexer.tokenize()

        # If lexical errors occurred (e.g. invalid backslash '\' or unterminated string),
        # do not run Parser on the incomplete token stream as it causes misleading syntax errors.
        if lexical_errors:
            lex_only_errors = [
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
            return ParserParseResponse(
                success=False,
                ast=None,
                errors=lex_only_errors,
                error_count=len(lex_only_errors),
                statistics=ParserStats(
                    total_tokens=len(tokens),
                    ast_nodes=0,
                    declarations_count=0,
                ),
            )

        # Step 2: Syntactic analysis
        parser = Parser(tokens)
        program_ast, syntax_errors = parser.parse()

        combined_errors = [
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

        total_nodes = count_nodes(program_ast)
        decl_count = len(program_ast.declarations)

        stats = ParserStats(
            total_tokens=len(tokens),
            ast_nodes=total_nodes,
            declarations_count=decl_count,
        )

        return ParserParseResponse(
            success=len(combined_errors) == 0,
            ast=program_ast.to_dict(),
            errors=combined_errors,
            error_count=len(combined_errors),
            statistics=stats,
        )
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Parsing failed unexpectedly: {str(exc)}",
        )
