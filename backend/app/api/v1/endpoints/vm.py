"""NeuroVM Virtual Machine Execution Engine API Endpoints."""

import asyncio
import threading
import time
import uuid
from typing import Dict, List, Optional
from fastapi import APIRouter, HTTPException, status
from app.compiler.lexer import Lexer
from app.compiler.parser import Parser
from app.compiler.semantic import SemanticAnalyzer
from app.compiler.ir import IRGenerator
from app.compiler.optimization import IROptimizer, OptimizationLevel
from app.compiler.codegen import NeuroVMCodeGenerator
from app.compiler.interpreter import NeuroLangInterpreter, ExecutionResult, NeuroLangRuntimeError
from app.schemas.lexer import LexicalErrorResponse
from app.schemas.parser import SyntaxErrorResponse
from app.schemas.semantic import SemanticErrorResponse
from app.schemas.codegen import (
    BytecodeInstructionResponse,
    CodegenDiagnosticResponse,
)
from app.schemas.vm import (
    VMExecuteRequest,
    VMExecuteResponse,
    VMInputRequest,
    VMCancelRequest,
    VMDiagnosticResponse,
    VMTraceStepResponse,
    VMStats,
    VMPipelineDiagnostics,
    VMDebugRequest,
    VMDebugResponse,
    VMDebugSnapshotResponse,
)

router = APIRouter()


class InteractiveExecutionSession:
    """Thread-safe pause/resume execution session for interactive NeuroLang lo() input."""

    INPUT_TIMEOUT_SECONDS = 300.0

    def __init__(
        self,
        session_id: str,
        optimization_level: str,
        bytecode_instructions: List[BytecodeInstructionResponse],
        assembly_text: str,
        ir_count: int,
        start_time: float,
        record_trace: bool,
    ) -> None:
        self.session_id = session_id
        self.optimization_level = optimization_level
        self.bytecode_instructions = bytecode_instructions
        self.assembly_text = assembly_text
        self.ir_count = ir_count
        self.start_time = start_time
        self.record_trace = record_trace

        self.wait_for_state_event = threading.Event()
        self.resume_event = threading.Event()
        self.pending_prompt: Optional[str] = None
        self.submitted_input: Optional[str] = None
        self.cancelled: bool = False
        self.finished: bool = False
        self.result: Optional[ExecutionResult] = None
        self.interpreter: Optional[NeuroLangInterpreter] = None

    def input_provider(self, prompt: str) -> str:
        """Called inside the interpreter worker thread whenever lo() needs user input."""
        if self.cancelled:
            raise NeuroLangRuntimeError("R4008", "Execution cancelled by user.", 0, 0)
        self.pending_prompt = prompt
        self.resume_event.clear()
        self.wait_for_state_event.set()

        received = self.resume_event.wait(timeout=self.INPUT_TIMEOUT_SECONDS)
        if not received:
            raise NeuroLangRuntimeError(
                "R4007",
                f"Input timed out after {int(self.INPUT_TIMEOUT_SECONDS)} seconds.",
                0,
                0,
            )
        if self.cancelled:
            raise NeuroLangRuntimeError("R4008", "Execution cancelled by user.", 0, 0)

        value = self.submitted_input if self.submitted_input is not None else ""
        self.submitted_input = None
        self.pending_prompt = None
        return value

    def cancel_check(self) -> bool:
        return self.cancelled


_SESSIONS: Dict[str, InteractiveExecutionSession] = {}
_SESSIONS_LOCK = threading.Lock()
# threading.stack_size(64 MB) is process-global, so cap concurrent interactive
# session threads to bound virtual stack reservation (16 * 64 MB = 1 GB max).
MAX_ACTIVE_SESSIONS = 16
SESSION_MAX_AGE_SECONDS = 600.0


def _purge_stale_sessions() -> None:
    """Drop finished or expired sessions; abandoned ones used to live in _SESSIONS forever."""
    now = time.perf_counter()
    with _SESSIONS_LOCK:
        for sid, s in list(_SESSIONS.items()):
            if s.finished or now - s.start_time > SESSION_MAX_AGE_SECONDS:
                s.cancelled = True
                s.resume_event.set()  # release a worker thread that is still blocked on lo()
                _SESSIONS.pop(sid, None)


def _build_execute_response(
    session: Optional[InteractiveExecutionSession],
    exec_res: Optional[ExecutionResult],
    opt_level_val: str,
    bytecode_resp: List[BytecodeInstructionResponse],
    assembly_text: str,
    ir_count: int,
    elapsed_ms: float,
    waiting: bool = False,
    semantic_warnings: Optional[List[SemanticErrorResponse]] = None,
) -> VMExecuteResponse:
    """Builds a uniform VMExecuteResponse for completed, failed, cancelled, or waiting sessions."""
    if waiting and session is not None and session.interpreter is not None:
        return VMExecuteResponse(
            success=True,
            compilation_success=True,
            execution_status="waiting_for_input",
            session_id=session.session_id,
            input_prompt=session.pending_prompt or "",
            program_output=list(session.interpreter.output),
            output_text="\n".join(session.interpreter.output),
            optimization_level=opt_level_val,
            bytecode_instructions=bytecode_resp,
            assembly_text=assembly_text,
            stats=VMStats(
                step_count=session.interpreter.step_count,
                execution_time_ms=elapsed_ms,
                max_stack_depth=0,
                call_frames_created=len(session.interpreter.env_stack),
                return_code=None,
                bytecode_instruction_count=ir_count,
            ),
            diagnostics=VMPipelineDiagnostics(semantic_errors=semantic_warnings or []),
            trace=[],
            final_memory=session.interpreter._serialize_env(session.interpreter.global_env),
        )

    assert exec_res is not None
    runtime_errs = []
    if not exec_res.success and exec_res.error_message:
        runtime_errs.append(
            VMDiagnosticResponse(
                code=exec_res.error_code or "R4000",
                message=exec_res.error_message,
                line=exec_res.error_line,
                column=exec_res.error_column,
                severity="error",
            )
        )

    trace_resp = [
        VMTraceStepResponse(
            step=st.step_index,
            instruction_pointer=st.line,
            opcode=st.action,
            operand=st.scope,
            stack_after=[],
            memory_changes=st.variables,
        )
        for st in exec_res.trace
    ]

    return VMExecuteResponse(
        success=exec_res.success,
        compilation_success=True,
        execution_status=exec_res.status,
        session_id=None,
        input_prompt=None,
        program_output=exec_res.output,
        output_text="\n".join(exec_res.output),
        optimization_level=opt_level_val,
        bytecode_instructions=bytecode_resp,
        assembly_text=assembly_text,
        stats=VMStats(
            step_count=exec_res.step_count,
            execution_time_ms=elapsed_ms,
            max_stack_depth=0,
            call_frames_created=1,
            return_code=0 if exec_res.success else 1,
            bytecode_instruction_count=ir_count,
        ),
        diagnostics=VMPipelineDiagnostics(
            semantic_errors=semantic_warnings or [],
            runtime_diagnostics=runtime_errs,
        ),
        trace=trace_resp,
        final_memory=exec_res.final_memory,
    )


@router.post(
    "/execute",
    response_model=VMExecuteResponse,
    summary="Execute NeuroLang in NeuroVM",
    description="Compiles NeuroLang source code through all stages and interprets the generated bytecode in the NeuroVM virtual machine.",
)
async def execute_program(request: VMExecuteRequest) -> VMExecuteResponse:
    """Compile and execute NeuroLang source code returning console output and runtime metrics."""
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
            return VMExecuteResponse(
                success=False,
                compilation_success=False,
                execution_status="compilation_failed",
                program_output=[],
                output_text="",
                optimization_level=opt_level.value,
                bytecode_instructions=[],
                assembly_text="",
                stats=VMStats(
                    step_count=0,
                    execution_time_ms=elapsed_ms,
                    max_stack_depth=0,
                    call_frames_created=0,
                    return_code=None,
                    bytecode_instruction_count=0,
                ),
                diagnostics=VMPipelineDiagnostics(lexical_errors=lex_resp),
                trace=[],
                final_memory={},
            )

        # Step 2: Parsing & AST generation
        parser = Parser(tokens)
        ast, syntax_errors = parser.parse()

        if syntax_errors or ast is None:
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
            return VMExecuteResponse(
                success=False,
                compilation_success=False,
                execution_status="compilation_failed",
                program_output=[],
                output_text="",
                optimization_level=opt_level.value,
                bytecode_instructions=[],
                assembly_text="",
                stats=VMStats(
                    step_count=0,
                    execution_time_ms=elapsed_ms,
                    max_stack_depth=0,
                    call_frames_created=0,
                    return_code=None,
                    bytecode_instruction_count=0,
                ),
                diagnostics=VMPipelineDiagnostics(syntax_errors=syn_resp),
                trace=[],
                final_memory={},
            )

        # Step 3: Semantic analysis & type checking
        semantic_analyzer = SemanticAnalyzer(
            ast,
            project_files=request.project_files,
            current_file=request.current_file,
        )
        semantic_errors = semantic_analyzer.analyze()

        if any(getattr(e, "severity", "error") == "error" for e in semantic_errors):
            elapsed_ms = round((time.perf_counter() - t0) * 1000, 2)
            sem_resp = [
                SemanticErrorResponse(
                    code=de.code.value if hasattr(de.code, "value") else str(de.code),
                    message=de.message,
                    line=de.line,
                    column=de.column,
                    start_offset=de.start_offset,
                    end_offset=de.end_offset,
                    severity=de.severity,
                    context=de.context,
                )
                for de in semantic_errors
            ]
            return VMExecuteResponse(
                success=False,
                compilation_success=False,
                execution_status="compilation_failed",
                program_output=[],
                output_text="",
                optimization_level=opt_level.value,
                bytecode_instructions=[],
                assembly_text="",
                stats=VMStats(
                    step_count=0,
                    execution_time_ms=elapsed_ms,
                    max_stack_depth=0,
                    call_frames_created=0,
                    return_code=None,
                    bytecode_instruction_count=0,
                ),
                diagnostics=VMPipelineDiagnostics(semantic_errors=sem_resp),
                trace=[],
                final_memory={},
            )

        sem_warnings = [
            SemanticErrorResponse(
                code=de.code.value if hasattr(de.code, "value") else str(de.code),
                message=de.message,
                line=de.line,
                column=de.column,
                start_offset=de.start_offset,
                end_offset=de.end_offset,
                severity=de.severity,
                context=de.context,
            )
            for de in semantic_errors
        ]

        # Step 4: Three-Address Code (TAC) generation
        ir_generator = IRGenerator(ast, symbol_table=semantic_analyzer.symbol_table)
        raw_ir = ir_generator.generate()

        # Step 5: IR Optimization
        optimizer = IROptimizer()
        opt_report = optimizer.optimize(raw_ir, level=opt_level)
        optimized_ir = opt_report.optimized_instructions

        # Step 6: Target IR/Assembly representation for Visualizer
        code_gen = NeuroVMCodeGenerator(optimized_ir)
        bytecode, _ = code_gen.generate()
        bytecode_resp = [BytecodeInstructionResponse(**b.to_dict()) for b in bytecode]
        assembly_text = "\n".join(instr.to_tac() for instr in optimized_ir)

        # Step 7: NeuroLang 2.0 Controlled Execution Engine
        if not request.interactive:
            interp = NeuroLangInterpreter(
                ast,
                project_files=request.project_files,
                inputs=request.inputs,
                record_trace=request.trace_enabled,
            )
            exec_res = await asyncio.to_thread(interp.run)  # CPU-bound: keep the event loop free
            elapsed_ms = round((time.perf_counter() - t0) * 1000, 2)
            return _build_execute_response(
                session=None,
                exec_res=exec_res,
                opt_level_val=opt_level.value,
                bytecode_resp=bytecode_resp,
                assembly_text=assembly_text,
                ir_count=len(optimized_ir),
                elapsed_ms=elapsed_ms,
                waiting=False,
                semantic_warnings=sem_warnings,
            )

        _purge_stale_sessions()
        with _SESSIONS_LOCK:
            if len(_SESSIONS) >= MAX_ACTIVE_SESSIONS:
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail="Too many active interactive sessions. Finish or cancel one first.",
                )
        session_id = str(uuid.uuid4())
        session = InteractiveExecutionSession(
            session_id=session_id,
            optimization_level=opt_level.value,
            bytecode_instructions=bytecode_resp,
            assembly_text=assembly_text,
            ir_count=len(optimized_ir),
            start_time=t0,
            record_trace=request.trace_enabled,
        )
        interp = NeuroLangInterpreter(
            ast,
            project_files=request.project_files,
            inputs=request.inputs,
            record_trace=request.trace_enabled,
            input_provider=session.input_provider,
            cancel_check=session.cancel_check,
        )
        session.interpreter = interp

        with _SESSIONS_LOCK:
            _SESSIONS[session_id] = session

        def _worker() -> None:
            try:
                res = interp.run()
                session.result = res
            finally:
                session.finished = True
                session.wait_for_state_event.set()

        # Windows default thread stack is 1 MB, which can overflow on deep NeuroLang recursion.
        # NOTE: threading.stack_size() is process-global and affects all subsequently
        # created threads (including asyncio.to_thread pool workers), which is why
        # MAX_ACTIVE_SESSIONS is capped at 16.
        try:
            threading.stack_size(64 * 1024 * 1024)
        except (ValueError, RuntimeError):
            pass
        thread = threading.Thread(target=_worker, daemon=True)
        thread.start()

        await asyncio.to_thread(session.wait_for_state_event.wait, 30.0)
        elapsed_ms = round((time.perf_counter() - t0) * 1000, 2)

        if not session.finished:
            return _build_execute_response(
                session=session,
                exec_res=None,
                opt_level_val=opt_level.value,
                bytecode_resp=bytecode_resp,
                assembly_text=assembly_text,
                ir_count=len(optimized_ir),
                elapsed_ms=elapsed_ms,
                waiting=True,
            )

        with _SESSIONS_LOCK:
            _SESSIONS.pop(session_id, None)

        return _build_execute_response(
            session=session,
            exec_res=session.result,
            opt_level_val=opt_level.value,
            bytecode_resp=bytecode_resp,
            assembly_text=assembly_text,
            ir_count=len(optimized_ir),
            elapsed_ms=elapsed_ms,
            waiting=False,
        )

    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"NeuroVM execution failure: {str(exc)}",
        )


@router.post(
    "/input",
    response_model=VMExecuteResponse,
    summary="Submit Interactive Input to Paused Execution",
    description="Supplies user input for a paused lo() call and resumes execution until the next lo() or completion.",
)
async def submit_program_input(request: VMInputRequest) -> VMExecuteResponse:
    """Provide input to a waiting NeuroLang execution session and resume."""
    with _SESSIONS_LOCK:
        session = _SESSIONS.get(request.session_id)

    if session is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Execution session '{request.session_id}' not found or already completed.",
        )

    if session.pending_prompt is None and not session.finished:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Session is not waiting for input.")
    session.submitted_input = request.value
    session.wait_for_state_event.clear()
    session.resume_event.set()

    await asyncio.to_thread(session.wait_for_state_event.wait, 30.0)
    elapsed_ms = round((time.perf_counter() - session.start_time) * 1000, 2)

    if not session.finished:
        return _build_execute_response(
            session=session,
            exec_res=None,
            opt_level_val=session.optimization_level,
            bytecode_resp=session.bytecode_instructions,
            assembly_text=session.assembly_text,
            ir_count=session.ir_count,
            elapsed_ms=elapsed_ms,
            waiting=True,
        )

    with _SESSIONS_LOCK:
        _SESSIONS.pop(request.session_id, None)

    return _build_execute_response(
        session=session,
        exec_res=session.result,
        opt_level_val=session.optimization_level,
        bytecode_resp=session.bytecode_instructions,
        assembly_text=session.assembly_text,
        ir_count=session.ir_count,
        elapsed_ms=elapsed_ms,
        waiting=False,
    )


@router.post(
    "/cancel",
    response_model=VMExecuteResponse,
    summary="Cancel Paused Interactive Execution",
    description="Cancels a paused NeuroLang execution session and cleans up resources.",
)
async def cancel_program_execution(request: VMCancelRequest) -> VMExecuteResponse:
    """Cancel a waiting interactive execution session."""
    with _SESSIONS_LOCK:
        session = _SESSIONS.get(request.session_id)

    if session is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Execution session '{request.session_id}' not found or already completed.",
        )

    session.cancelled = True
    session.wait_for_state_event.clear()
    session.resume_event.set()

    await asyncio.to_thread(session.wait_for_state_event.wait, 5.0)
    elapsed_ms = round((time.perf_counter() - session.start_time) * 1000, 2)

    with _SESSIONS_LOCK:
        _SESSIONS.pop(request.session_id, None)

    exec_res = session.result or ExecutionResult(
        success=False,
        status="cancelled",
        output=list(session.interpreter.output) if session.interpreter else [],
        error_code="R4008",
        error_message="Execution cancelled by user.",
    )
    return _build_execute_response(
        session=session,
        exec_res=exec_res,
        opt_level_val=session.optimization_level,
        bytecode_resp=session.bytecode_instructions,
        assembly_text=session.assembly_text,
        ir_count=session.ir_count,
        elapsed_ms=elapsed_ms,
        waiting=False,
    )


@router.post(
    "/debug",
    response_model=VMDebugResponse,
    summary="Interactive Debugger Session for NeuroVM",
    description="Compiles NeuroLang source code and runs the NeuroVMDebugger to capture a complete step-by-step state timeline.",
)
async def debug_program(request: VMDebugRequest) -> VMDebugResponse:
    """Compile and debug NeuroLang source code returning step snapshots for interactive stepping."""
    source = request.source_code
    t0 = time.perf_counter()

    opt_level_str = request.optimization_level.upper()
    if opt_level_str not in ("O0", "O1", "O2"):
        opt_level = OptimizationLevel.O1
    else:
        opt_level = OptimizationLevel(opt_level_str)

    try:
        # Lexical analysis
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
            return VMDebugResponse(
                success=False,
                compilation_success=False,
                execution_status="compilation_failed",
                total_steps=0,
                bytecode_instructions=[],
                assembly_text="",
                snapshots=[],
                program_output=[],
                output_text="",
                diagnostics=VMPipelineDiagnostics(lexical_errors=lex_resp),
                stats=VMStats(
                    step_count=0,
                    execution_time_ms=elapsed_ms,
                    max_stack_depth=0,
                    call_frames_created=0,
                    return_code=None,
                    bytecode_instruction_count=0,
                ),
            )

        # Parsing & AST
        parser = Parser(tokens)
        ast, syntax_errors = parser.parse()
        if syntax_errors or ast is None:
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
            return VMDebugResponse(
                success=False,
                compilation_success=False,
                execution_status="compilation_failed",
                total_steps=0,
                bytecode_instructions=[],
                assembly_text="",
                snapshots=[],
                program_output=[],
                output_text="",
                diagnostics=VMPipelineDiagnostics(syntax_errors=syn_resp),
                stats=VMStats(
                    step_count=0,
                    execution_time_ms=elapsed_ms,
                    max_stack_depth=0,
                    call_frames_created=0,
                    return_code=None,
                    bytecode_instruction_count=0,
                ),
            )

        # Step 3: Semantic analysis & type checking
        semantic_analyzer = SemanticAnalyzer(
            ast,
            project_files=request.project_files,
            current_file=request.current_file,
        )
        semantic_errors = semantic_analyzer.analyze()

        if any(getattr(e, "severity", "error") == "error" for e in semantic_errors):
            elapsed_ms = round((time.perf_counter() - t0) * 1000, 2)
            sem_resp = [
                SemanticErrorResponse(
                    code=de.code.value if hasattr(de.code, "value") else str(de.code),
                    message=de.message,
                    line=de.line,
                    column=de.column,
                    start_offset=de.start_offset,
                    end_offset=de.end_offset,
                    severity=de.severity,
                    context=de.context,
                )
                for de in semantic_errors
            ]
            return VMDebugResponse(
                success=False,
                compilation_success=False,
                execution_status="compilation_failed",
                total_steps=0,
                bytecode_instructions=[],
                assembly_text="",
                snapshots=[],
                program_output=[],
                output_text="",
                diagnostics=VMPipelineDiagnostics(semantic_errors=sem_resp),
                stats=VMStats(
                    step_count=0,
                    execution_time_ms=elapsed_ms,
                    max_stack_depth=0,
                    call_frames_created=0,
                    return_code=None,
                    bytecode_instruction_count=0,
                ),
            )

        sem_warnings = [
            SemanticErrorResponse(
                code=de.code.value if hasattr(de.code, "value") else str(de.code),
                message=de.message,
                line=de.line,
                column=de.column,
                start_offset=de.start_offset,
                end_offset=de.end_offset,
                severity=de.severity,
                context=de.context,
            )
            for de in semantic_errors
        ]

        # Step 4: Three-Address Code (TAC) generation
        ir_generator = IRGenerator(ast, symbol_table=semantic_analyzer.symbol_table)
        raw_ir = ir_generator.generate()

        # Step 5: IR Optimization
        optimizer = IROptimizer()
        opt_report = optimizer.optimize(raw_ir, level=opt_level)
        optimized_ir = opt_report.optimized_instructions

        # Step 6: Target NeuroVM bytecode generation
        code_gen = NeuroVMCodeGenerator(optimized_ir)
        bytecode, codegen_diagnostics = code_gen.generate()
        assembly_text = code_gen.get_assembly_text()

        if codegen_diagnostics:
            has_fatal = any(d.severity == "error" for d in codegen_diagnostics)
            if has_fatal:
                elapsed_ms = round((time.perf_counter() - t0) * 1000, 2)
                cd_resp = [
                    CodegenDiagnosticResponse(
                        code=cd.code,
                        message=cd.message,
                        instruction_id=cd.instruction_id,
                        line=cd.line,
                        column=cd.column,
                        severity=cd.severity,
                        context=cd.context,
                    )
                    for cd in codegen_diagnostics
                ]
                return VMDebugResponse(
                    success=False,
                    compilation_success=False,
                    execution_status="compilation_failed",
                    total_steps=0,
                    bytecode_instructions=[],
                    assembly_text="",
                    snapshots=[],
                    program_output=[],
                    output_text="",
                    diagnostics=VMPipelineDiagnostics(codegen_diagnostics=cd_resp),
                    stats=VMStats(
                        step_count=0,
                        execution_time_ms=elapsed_ms,
                        max_stack_depth=0,
                        call_frames_created=0,
                        return_code=None,
                        bytecode_instruction_count=0,
                    ),
                )

        # Run NeuroLang 2.0 Interpreter with step-by-step execution trace
        interp = NeuroLangInterpreter(
            ast,
            inputs=request.inputs,
            record_trace=True,
        )
        exec_res = interp.run()

        runtime_errs = []
        if not exec_res.success and exec_res.error_message:
            runtime_errs.append(
                VMDiagnosticResponse(
                    code=exec_res.error_code or "R4000",
                    message=exec_res.error_message,
                    line=exec_res.error_line,
                    column=exec_res.error_column,
                    severity="error",
                )
            )

        snapshots_resp = []
        for idx, st in enumerate(exec_res.trace):
            is_last = idx == len(exec_res.trace) - 1
            snap_status = exec_res.status if is_last else "running"
            is_global = st.scope == "global"
            snapshots_resp.append(
                VMDebugSnapshotResponse(
                    step=st.step_index,
                    ip=st.line,
                    instruction={
                        "opcode": st.action,
                        "operand": st.scope,
                        "line": st.line,
                        "asm": f"Line {st.line}: {st.action} ({st.scope})",
                    },
                    stack=[f"L{st.line} · {st.action}"],
                    memory={
                        "globals": st.variables if is_global else {},
                        "locals": {} if is_global else st.variables,
                    },
                    call_stack=[{"func_name": st.scope, "return_ip": st.line}],
                    output=st.output_snapshot,
                    status=snap_status,
                    return_code=(0 if exec_res.success else 1) if is_last else None,
                    diagnostics=(
                        [{"code": d.code, "message": d.message, "line": d.line} for d in runtime_errs]
                        if is_last and runtime_errs
                        else []
                    ),
                )
            )

        run_success = exec_res.success
        elapsed_ms = round((time.perf_counter() - t0) * 1000, 2)

        stats = VMStats(
            step_count=exec_res.step_count,
            execution_time_ms=elapsed_ms,
            max_stack_depth=0,
            call_frames_created=1,
            return_code=0 if exec_res.success else 1,
            bytecode_instruction_count=len(bytecode),
        )

        return VMDebugResponse(
            success=run_success,
            compilation_success=True,
            execution_status=exec_res.status,
            total_steps=len(snapshots_resp),
            bytecode_instructions=[
                BytecodeInstructionResponse(**b.to_dict()) for b in bytecode
            ],
            assembly_text=assembly_text,
            snapshots=snapshots_resp,
            program_output=exec_res.output,
            output_text="\n".join(exec_res.output),
            diagnostics=VMPipelineDiagnostics(
            semantic_errors=semantic_warnings or [],
            runtime_diagnostics=runtime_errs,
        ),
            stats=stats,
        )

    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"NeuroVM debug session failure: {str(exc)}",
        )
