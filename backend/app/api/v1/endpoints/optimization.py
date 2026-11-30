"""Optimization and Control Flow Graph API Endpoints for NeuroLang."""

import time
from fastapi import APIRouter, HTTPException, status
from app.compiler.lexer import Lexer
from app.compiler.parser import Parser
from app.compiler.semantic import SemanticAnalyzer
from app.compiler.ir import IRGenerator
from app.compiler.optimization import IROptimizer, OptimizationLevel
from app.schemas.lexer import LexicalErrorResponse
from app.schemas.parser import SyntaxErrorResponse
from app.schemas.semantic import SemanticErrorResponse
from app.schemas.ir import IRInstructionResponse, IRDiagnostics
from app.schemas.optimization import (
    OptimizationOptimizeRequest,
    OptimizationOptimizeResponse,
    OptimizationStats,
    CFGResponse,
    CFGNodeResponse,
    CFGEdgeResponse,
)

router = APIRouter()


@router.post(
    "/optimize",
    response_model=OptimizationOptimizeResponse,
    summary="Optimize NeuroLang IR and Build Control Flow Graph (CFG)",
    description="Validates NeuroLang source code, generates Three-Address Code, partitions into Basic Blocks, builds CFG, and applies configurable optimization passes (O0, O1, O2).",
)
async def optimize_code(request: OptimizationOptimizeRequest) -> OptimizationOptimizeResponse:
    """Safely compile, generate IR, build CFG, and optimize NeuroLang code."""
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
            return OptimizationOptimizeResponse(
                success=False,
                original_instructions=[],
                optimized_instructions=[],
                original_tac="",
                optimized_tac="",
                cfg_before=None,
                cfg_after=None,
                stats=OptimizationStats(
                    original_instruction_count=0,
                    optimized_instruction_count=0,
                    instructions_removed=0,
                    instructions_transformed=0,
                    passes_applied=[],
                    optimization_level=opt_level.value,
                    optimization_time_ms=elapsed_ms,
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
            return OptimizationOptimizeResponse(
                success=False,
                original_instructions=[],
                optimized_instructions=[],
                original_tac="",
                optimized_tac="",
                cfg_before=None,
                cfg_after=None,
                stats=OptimizationStats(
                    original_instruction_count=0,
                    optimized_instruction_count=0,
                    instructions_removed=0,
                    instructions_transformed=0,
                    passes_applied=[],
                    optimization_level=opt_level.value,
                    optimization_time_ms=elapsed_ms,
                ),
                diagnostics=IRDiagnostics(syntax_errors=syn_resp),
            )

        # Step 3: Semantic analysis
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
            return OptimizationOptimizeResponse(
                success=False,
                original_instructions=[],
                optimized_instructions=[],
                original_tac="",
                optimized_tac="",
                cfg_before=None,
                cfg_after=None,
                stats=OptimizationStats(
                    original_instruction_count=0,
                    optimized_instruction_count=0,
                    instructions_removed=0,
                    instructions_transformed=0,
                    passes_applied=[],
                    optimization_level=opt_level.value,
                    optimization_time_ms=elapsed_ms,
                ),
                diagnostics=IRDiagnostics(semantic_errors=sem_resp),
            )

        # Step 4: IR Generation
        ir_generator = IRGenerator(program_ast, symbol_table=semantic_analyzer.symbol_table)
        original_instructions = ir_generator.generate()

        # Step 5: Optimization Pipeline & CFG
        optimizer = IROptimizer()
        report = optimizer.optimize(original_instructions, level=opt_level)

        # Convert CFG before & after to response schema
        def serialize_cfg(cfg) -> CFGResponse:
            nodes_resp = [
                CFGNodeResponse(
                    id=b.name,
                    block_id=b.block_id,
                    label=b.label,
                    instruction_count=len(b.instructions),
                    tac_lines=[i.to_tac() for i in b.instructions],
                    predecessors=sorted(list(b.predecessors)),
                    successors=sorted(list(b.successors)),
                )
                for b in cfg.blocks
            ]
            edges_resp = [
                CFGEdgeResponse(
                    from_block=e.from_block,
                    to_block=e.to_block,
                    edge_type=e.edge_type,
                    condition_value=e.condition_value,
                )
                for e in cfg.edges
            ]
            return CFGResponse(
                nodes=nodes_resp,
                edges=edges_resp,
                entry_block=cfg.entry_block,
                exit_blocks=cfg.exit_blocks,
                total_nodes=len(nodes_resp),
                total_edges=len(edges_resp),
                unresolved_targets=cfg.unresolved_targets,
            )

        orig_instrs_resp = [
            IRInstructionResponse(
                id=i.id,
                opcode=i.opcode.value,
                destination=i.destination,
                operand1=i.operand1,
                operand2=i.operand2,
                operator=i.operator,
                label=i.label,
                line=i.line,
                column=i.column,
                tac=i.to_tac(),
                metadata=i.metadata or {},
            )
            for i in report.original_instructions
        ]

        opt_instrs_resp = [
            IRInstructionResponse(
                id=i.id,
                opcode=i.opcode.value,
                destination=i.destination,
                operand1=i.operand1,
                operand2=i.operand2,
                operator=i.operator,
                label=i.label,
                line=i.line,
                column=i.column,
                tac=i.to_tac(),
                metadata=i.metadata or {},
            )
            for i in report.optimized_instructions
        ]

        elapsed_ms = round((time.perf_counter() - t0) * 1000, 2)

        return OptimizationOptimizeResponse(
            success=True,
            original_instructions=orig_instrs_resp,
            optimized_instructions=opt_instrs_resp,
            original_tac="\n".join(i.to_tac() for i in report.original_instructions),
            optimized_tac="\n".join(i.to_tac() for i in report.optimized_instructions),
            cfg_before=serialize_cfg(report.cfg_before),
            cfg_after=serialize_cfg(report.cfg_after),
            stats=OptimizationStats(
                original_instruction_count=report.original_count,
                optimized_instruction_count=report.optimized_count,
                instructions_removed=report.instructions_removed,
                instructions_transformed=report.instructions_transformed,
                passes_applied=report.passes_applied,
                optimization_level=opt_level.value,
                optimization_time_ms=elapsed_ms,
            ),
            diagnostics=IRDiagnostics(),
        )

    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Optimization failed unexpectedly: {str(exc)}",
        )
