"""Intermediate Representation (IR) API Endpoints for NeuroLang source code."""

import time
from fastapi import APIRouter, HTTPException, status
from app.compiler.lexer import Lexer
from app.compiler.parser import Parser
from app.compiler.semantic import SemanticAnalyzer
from app.compiler.ir import IRGenerator
from app.schemas.lexer import LexicalErrorResponse
from app.schemas.parser import SyntaxErrorResponse
from app.schemas.semantic import SemanticErrorResponse
from app.schemas.ir import (
    IRGenerateRequest,
    IRGenerateResponse,
    IRInstructionResponse,
    IRStats,
    IRDiagnostics,
)

router = APIRouter()


@router.post(
    "/generate",
    response_model=IRGenerateResponse,
    summary="Generate Intermediate Representation (TAC)",
    description="Compiles NeuroLang source code through Lexer, Parser, and Semantic Analyzer, and generates Three-Address Code (TAC) intermediate representation.",
)
async def generate_ir(request: IRGenerateRequest) -> IRGenerateResponse:
    """Safely validate and translate NeuroLang source code into Three-Address Code."""
    source = request.source_code
    t0 = time.perf_counter()

    try:
        # Step 1: Lexical analysis
        lexer = Lexer(source)
        tokens, lexical_errors = lexer.tokenize()

        if lexical_errors:
            elapsed_ms = round((time.perf_counter() - t0) * 1000, 2)
            lex_resp = [
                LexicalErrorResponse(
                    code=le.code,
                    message=le.message,
                    line=le.line,
                    column=le.column,
                    lexeme=le.lexeme,
                    start_offset=le.start_offset,
                    end_offset=le.end_offset,
                    severity=le.severity,
                )
                for le in lexical_errors
            ]
            return IRGenerateResponse(
                success=False,
                instructions=[],
                tac_text="",
                stats=IRStats(
                    instruction_count=0,
                    temporary_count=0,
                    label_count=0,
                    generation_time_ms=elapsed_ms,
                ),
                diagnostics=IRDiagnostics(lexical_errors=lex_resp),
            )

        # Step 2: Syntactic analysis
        parser = Parser(tokens)
        program_ast, syntax_errors = parser.parse()

        if syntax_errors:
            elapsed_ms = round((time.perf_counter() - t0) * 1000, 2)
            syn_resp = [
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
            return IRGenerateResponse(
                success=False,
                instructions=[],
                tac_text="",
                stats=IRStats(
                    instruction_count=0,
                    temporary_count=0,
                    label_count=0,
                    generation_time_ms=elapsed_ms,
                ),
                diagnostics=IRDiagnostics(syntax_errors=syn_resp),
            )

        # Step 3: Semantic analysis & type checking
        semantic_analyzer = SemanticAnalyzer(program_ast)
        semantic_errors = semantic_analyzer.analyze()

        if any(getattr(e, "severity", "error") == "error" for e in semantic_errors):
            elapsed_ms = round((time.perf_counter() - t0) * 1000, 2)
            sem_resp = [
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
            return IRGenerateResponse(
                success=False,
                instructions=[],
                tac_text="",
                stats=IRStats(
                    instruction_count=0,
                    temporary_count=0,
                    label_count=0,
                    generation_time_ms=elapsed_ms,
                ),
                diagnostics=IRDiagnostics(semantic_errors=sem_resp),
            )

        # Step 4: Intermediate Representation Generation
        ir_generator = IRGenerator(program_ast, symbol_table=semantic_analyzer.symbol_table)
        instructions = ir_generator.generate()
        tac_text = ir_generator.get_tac_text()

        instructions_resp = [
            IRInstructionResponse(
                id=instr.id,
                opcode=instr.opcode.value,
                destination=instr.destination,
                operand1=instr.operand1,
                operand2=instr.operand2,
                operator=instr.operator,
                label=instr.label,
                line=instr.line,
                column=instr.column,
                tac=instr.to_tac(),
                metadata=instr.metadata or {},
            )
            for instr in instructions
        ]

        elapsed_ms = round((time.perf_counter() - t0) * 1000, 2)

        return IRGenerateResponse(
            success=True,
            instructions=instructions_resp,
            tac_text=tac_text,
            stats=IRStats(
                instruction_count=len(instructions_resp),
                temporary_count=ir_generator.temp_mgr.total_temps_count,
                label_count=ir_generator.temp_mgr.total_labels_count,
                generation_time_ms=elapsed_ms,
            ),
            diagnostics=IRDiagnostics(),
        )

    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"IR generation failed unexpectedly: {str(exc)}",
        )
