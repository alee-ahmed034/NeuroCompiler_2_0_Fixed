"""NeuroVM Bytecode Code Generation API Endpoints."""

import time
from fastapi import APIRouter, HTTPException, status
from app.compiler.lexer import Lexer
from app.compiler.parser import Parser
from app.compiler.semantic import SemanticAnalyzer
from app.compiler.ir import IRGenerator
from app.compiler.optimization import IROptimizer, OptimizationLevel
from app.compiler.codegen import NeuroVMCodeGenerator
from app.schemas.lexer import LexicalErrorResponse
from app.schemas.parser import SyntaxErrorResponse
from app.schemas.semantic import SemanticErrorResponse
from app.schemas.codegen import (
    CodegenGenerateRequest,
    CodegenGenerateResponse,
    BytecodeInstructionResponse,
    CodegenDiagnosticResponse,
    CodegenPipelineDiagnostics,
    CodegenStats,
)

router = APIRouter()


@router.post(
    "/generate",
    response_model=CodegenGenerateResponse,
    summary="Generate NeuroVM Bytecode",
    description="Executes the full compiler pipeline: Lexer -> Parser -> Semantic Analyzer -> IR Generator -> Optimizer -> NeuroVM Code Generator.",
)
async def generate_bytecode(request: CodegenGenerateRequest) -> CodegenGenerateResponse:
    """Compile NeuroLang source code into stack-based NeuroVM bytecode instructions."""
    source = request.source_code
    t0 = time.perf_counter()

    # Determine optimization level
    opt_level_str = request.optimization_level.upper()
    if opt_level_str not in ("O0", "O1", "O2"):
        opt_level = OptimizationLevel.O1
    else:
        opt_level = OptimizationLevel(opt_level_str)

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
            return CodegenGenerateResponse(
                success=False,
                optimization_level=opt_level.value,
                original_tac="",
                optimized_tac="",
                bytecode_instructions=[],
                assembly_text="",
                instruction_count=0,
                stats=CodegenStats(
                    bytecode_instruction_count=0,
                    ir_instruction_count=0,
                    generation_time_ms=elapsed_ms,
                ),
                diagnostics=CodegenPipelineDiagnostics(lexical_errors=lex_resp),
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
            return CodegenGenerateResponse(
                success=False,
                optimization_level=opt_level.value,
                original_tac="",
                optimized_tac="",
                bytecode_instructions=[],
                assembly_text="",
                instruction_count=0,
                stats=CodegenStats(
                    bytecode_instruction_count=0,
                    ir_instruction_count=0,
                    generation_time_ms=elapsed_ms,
                ),
                diagnostics=CodegenPipelineDiagnostics(syntax_errors=syn_resp),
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
            return CodegenGenerateResponse(
                success=False,
                optimization_level=opt_level.value,
                original_tac="",
                optimized_tac="",
                bytecode_instructions=[],
                assembly_text="",
                instruction_count=0,
                stats=CodegenStats(
                    bytecode_instruction_count=0,
                    ir_instruction_count=0,
                    generation_time_ms=elapsed_ms,
                ),
                diagnostics=CodegenPipelineDiagnostics(semantic_errors=sem_resp),
            )

        # Step 4: Intermediate Representation Generation
        ir_generator = IRGenerator(program_ast, symbol_table=semantic_analyzer.symbol_table)
        original_instructions = ir_generator.generate()
        original_tac = ir_generator.get_tac_text()

        # Step 5: IR Optimization
        optimizer = IROptimizer()
        report = optimizer.optimize(original_instructions, level=opt_level)
        optimized_instructions = report.optimized_instructions
        optimized_tac = "\n".join(i.to_tac() for i in optimized_instructions)

        # Step 6: NeuroVM Code Generation
        codegen = NeuroVMCodeGenerator(optimized_instructions)
        bytecode, codegen_diagnostics = codegen.generate()

        codegen_diag_resp = [
            CodegenDiagnosticResponse(
                code=d.code,
                message=d.message,
                instruction_id=d.instruction_id,
                line=d.line,
                column=d.column,
                severity=d.severity,
                context=d.context,
            )
            for d in codegen_diagnostics
        ]

        if any(d.severity == "error" for d in codegen_diagnostics):
            elapsed_ms = round((time.perf_counter() - t0) * 1000, 2)
            return CodegenGenerateResponse(
                success=False,
                optimization_level=opt_level.value,
                original_tac=original_tac,
                optimized_tac=optimized_tac,
                bytecode_instructions=[],
                assembly_text="",
                instruction_count=0,
                stats=CodegenStats(
                    bytecode_instruction_count=0,
                    ir_instruction_count=len(optimized_instructions),
                    generation_time_ms=elapsed_ms,
                ),
                diagnostics=CodegenPipelineDiagnostics(codegen_diagnostics=codegen_diag_resp),
            )

        bytecode_resp = [
            BytecodeInstructionResponse(
                index=b.index,
                opcode=b.opcode.value,
                operand=b.operand,
                source_ir_id=b.source_ir_id,
                line=b.line,
                column=b.column,
                asm=b.to_asm(),
                comment=b.comment,
            )
            for b in bytecode
        ]

        assembly_text = codegen.get_assembly_text()
        elapsed_ms = round((time.perf_counter() - t0) * 1000, 2)

        return CodegenGenerateResponse(
            success=True,
            optimization_level=opt_level.value,
            original_tac=original_tac,
            optimized_tac=optimized_tac,
            bytecode_instructions=bytecode_resp,
            assembly_text=assembly_text,
            instruction_count=len(bytecode_resp),
            stats=CodegenStats(
                bytecode_instruction_count=len(bytecode_resp),
                ir_instruction_count=len(optimized_instructions),
                generation_time_ms=elapsed_ms,
            ),
            diagnostics=CodegenPipelineDiagnostics(codegen_diagnostics=codegen_diag_resp),
        )

    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Bytecode code generation failed unexpectedly: {str(exc)}",
        )
