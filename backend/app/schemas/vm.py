"""Pydantic models for NeuroVM Execution Engine API serialization."""

from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field
from app.schemas.lexer import LexicalErrorResponse
from app.schemas.parser import SyntaxErrorResponse
from app.schemas.semantic import SemanticErrorResponse
from app.schemas.codegen import CodegenDiagnosticResponse, BytecodeInstructionResponse


class VMDiagnosticResponse(BaseModel):
    """Structured runtime diagnostic emitted by NeuroVM."""
    code: str = Field(..., description="Diagnostic code (e.g. R6001, R6002, R6007)")
    message: str = Field(..., description="Detailed explanation of the runtime fault")
    instruction_index: Optional[int] = Field(None, description="Bytecode instruction index where fault occurred")
    source_ir_id: Optional[int] = Field(None, description="Originating IR instruction ID if available")
    line: Optional[int] = Field(None, description="Source code line number")
    column: Optional[int] = Field(None, description="Source code column number")
    severity: str = Field("error", description="Diagnostic severity: error or warning")
    context: Optional[str] = Field(None, description="Contextual diagnostic details")


class VMTraceStepResponse(BaseModel):
    """Diagnostic trace record captured after executing a single bytecode step."""
    step: int = Field(..., description="1-based execution step counter")
    instruction_pointer: int = Field(..., description="Instruction pointer index")
    opcode: str = Field(..., description="Executed bytecode opcode name")
    operand: Optional[str] = Field(None, description="Instruction operand argument if applicable")
    stack_after: List[Any] = Field(default_factory=list, description="Operand stack elements following execution")
    memory_changes: Dict[str, Any] = Field(default_factory=dict, description="Variables modified during this step")


class VMStats(BaseModel):
    """Metrics and statistics from the NeuroVM execution session."""
    step_count: int = Field(..., description="Total instructions executed")
    execution_time_ms: float = Field(..., description="Virtual machine execution duration in milliseconds")
    max_stack_depth: int = Field(..., description="Peak operand stack depth reached during execution")
    call_frames_created: int = Field(..., description="Total function activation records allocated")
    return_code: Optional[Any] = Field(None, description="Program return value from main or final statement")
    bytecode_instruction_count: int = Field(..., description="Total bytecode instructions in compiled program")


class VMPipelineDiagnostics(BaseModel):
    """Comprehensive compilation and runtime diagnostics across all pipeline stages."""
    lexical_errors: List[LexicalErrorResponse] = Field(default_factory=list, description="Lexer diagnostics")
    syntax_errors: List[SyntaxErrorResponse] = Field(default_factory=list, description="Parser diagnostics")
    semantic_errors: List[SemanticErrorResponse] = Field(default_factory=list, description="Semantic diagnostics")
    codegen_diagnostics: List[CodegenDiagnosticResponse] = Field(default_factory=list, description="Codegen diagnostics")
    runtime_diagnostics: List[VMDiagnosticResponse] = Field(default_factory=list, description="Virtual machine runtime diagnostics")


class VMExecuteRequest(BaseModel):
    """Request payload for compiling and executing NeuroLang source code."""
    source_code: str = Field(..., description="NeuroLang source code to compile and run")
    optimization_level: str = Field("O1", description="Optimization level: 'O0', 'O1', or 'O2'")
    max_steps: int = Field(100000, description="Maximum instruction execution steps before halting")
    trace_enabled: bool = Field(False, description="Whether to capture step-by-step execution trace")
    max_trace_steps: int = Field(1000, description="Maximum number of trace steps to store")
    project_files: Optional[Dict[str, str]] = Field(None, description="Optional map of project file paths to source contents for 'shamil' imports")
    current_file: Optional[str] = Field(None, description="Current active file path in multi-file project")
    inputs: Optional[List[str]] = Field(None, description="Optional pre-supplied input values for 'lo()' calls")
    interactive: bool = Field(False, description="If true, pause execution when 'lo()' needs user input and return session_id")


class VMInputRequest(BaseModel):
    """Request payload to supply user input to a paused interactive execution session."""
    session_id: str = Field(..., description="Active execution session ID returned by /execute")
    value: str = Field("", description="User-entered value for the pending lo() call")


class VMCancelRequest(BaseModel):
    """Request payload to cancel a paused interactive execution session."""
    session_id: str = Field(..., description="Active execution session ID to cancel")


class VMExecuteResponse(BaseModel):
    """Complete response payload containing compilation status, program output, and VM metrics."""
    success: bool = Field(..., description="True if both compilation and runtime execution succeeded without error")
    compilation_success: bool = Field(..., description="True if source code parsed, typed, and generated bytecode")
    execution_status: str = Field(..., description="Status: 'completed', 'waiting_for_input', 'cancelled', 'runtime_error', 'limit_exceeded', or 'compilation_failed'")
    session_id: Optional[str] = Field(None, description="Execution session ID when waiting_for_input")
    input_prompt: Optional[str] = Field(None, description="Prompt text when execution is paused for lo() input")
    program_output: List[str] = Field(default_factory=list, description="Lines emitted via PRINT statements")
    output_text: str = Field("", description="Full concatenated text emitted to console standard output")
    optimization_level: str = Field(..., description="Applied optimization level")
    bytecode_instructions: List[BytecodeInstructionResponse] = Field(default_factory=list, description="Compiled bytecode instructions")
    assembly_text: str = Field("", description="Formatted target NeuroVM assembly representation")
    stats: VMStats = Field(..., description="Runtime execution metrics and resource utilization")
    diagnostics: VMPipelineDiagnostics = Field(..., description="Diagnostics collected across all stages")
    trace: List[VMTraceStepResponse] = Field(default_factory=list, description="Captured execution steps if trace_enabled")
    final_memory: Dict[str, Any] = Field(default_factory=dict, description="Final snapshot of global and local storage")


class VMDebugSnapshotResponse(BaseModel):
    """Snapshot of VM execution state at a specific step."""
    step: int = Field(..., description="0-based or 1-based step counter")
    ip: int = Field(..., description="Current instruction pointer offset")
    instruction: Optional[Dict[str, Any]] = Field(None, description="Bytecode instruction executed or about to execute")
    stack: List[Any] = Field(default_factory=list, description="Current operand stack elements")
    memory: Dict[str, Any] = Field(default_factory=dict, description="Global and local memory state")
    call_stack: List[Dict[str, Any]] = Field(default_factory=list, description="Call frames currently active")
    output: List[str] = Field(default_factory=list, description="Standard output lines emitted up to this step")
    status: str = Field(..., description="VM status: running, completed, runtime_error, or limit_exceeded")
    return_code: Optional[Any] = Field(None, description="Return code if halted")
    diagnostics: List[Dict[str, Any]] = Field(default_factory=list, description="Runtime diagnostics at this step")


class VMDebugRequest(BaseModel):
    """Request payload for stepping or generating a debug execution session."""
    source_code: str = Field(..., description="NeuroLang source code to compile and debug")
    optimization_level: str = Field("O1", description="Optimization level: 'O0', 'O1', or 'O2'")
    max_steps: int = Field(2000, description="Maximum instructions to execute in debug session")
    breakpoints: List[int] = Field(default_factory=list, description="Instruction index breakpoints")
    line_breakpoints: List[int] = Field(default_factory=list, description="Source line breakpoints")
    inputs: Optional[List[str]] = Field(None, description="Optional pre-supplied input values for 'lo()' calls")


class VMDebugResponse(BaseModel):
    """Response containing full debug snapshots, bytecode mapping, and diagnostics."""
    success: bool = Field(..., description="True if compilation succeeded and VM ran without error")
    compilation_success: bool = Field(..., description="True if source code compiled to bytecode")
    execution_status: str = Field(..., description="Final execution status")
    total_steps: int = Field(..., description="Total execution steps recorded")
    bytecode_instructions: List[BytecodeInstructionResponse] = Field(default_factory=list, description="Compiled bytecode instructions")
    assembly_text: str = Field("", description="Assembly formatted text")
    snapshots: List[VMDebugSnapshotResponse] = Field(default_factory=list, description="Ordered timeline of execution snapshots")
    program_output: List[str] = Field(default_factory=list, description="Final stdout lines")
    output_text: str = Field("", description="Concatenated stdout text")
    diagnostics: VMPipelineDiagnostics = Field(..., description="Compilation and runtime diagnostics")
    stats: VMStats = Field(..., description="Execution statistics")

