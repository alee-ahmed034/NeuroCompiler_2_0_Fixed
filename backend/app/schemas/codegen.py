"""Pydantic models for NeuroVM Bytecode Code Generation API serialization."""

from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field
from app.schemas.lexer import LexicalErrorResponse
from app.schemas.parser import SyntaxErrorResponse
from app.schemas.semantic import SemanticErrorResponse


class CodegenDiagnosticResponse(BaseModel):
    """Structured code generation diagnostic."""
    code: str = Field(..., description="Diagnostic code (e.g. G5001, G5002)")
    message: str = Field(..., description="Explanation of the code generation fault")
    instruction_id: Optional[int] = Field(None, description="Source IR instruction ID")
    line: Optional[int] = Field(None, description="Source line number")
    column: Optional[int] = Field(None, description="Source column number")
    severity: str = Field("error", description="Severity level: error or warning")
    context: Optional[str] = Field(None, description="Contextual diagnostic info")


class BytecodeInstructionResponse(BaseModel):
    """Structured representation of a single NeuroVM bytecode instruction."""
    index: int = Field(..., description="1-based sequential instruction index")
    opcode: str = Field(..., description="NeuroVM opcode name (e.g. PUSH_CONST, LOAD, STORE, ADD)")
    operand: Optional[str] = Field(None, description="Instruction operand argument if applicable")
    source_ir_id: Optional[int] = Field(None, description="Source IR instruction ID")
    line: Optional[int] = Field(None, description="Source code line coordinate")
    column: Optional[int] = Field(None, description="Source code column coordinate")
    asm: str = Field(..., description="Human-readable assembly text representation")
    comment: Optional[str] = Field(None, description="Informative instruction comment")


class CodegenPipelineDiagnostics(BaseModel):
    """Comprehensive compilation diagnostics across all pipeline stages."""
    lexical_errors: List[LexicalErrorResponse] = Field(default_factory=list, description="Lexer diagnostics")
    syntax_errors: List[SyntaxErrorResponse] = Field(default_factory=list, description="Parser diagnostics")
    semantic_errors: List[SemanticErrorResponse] = Field(default_factory=list, description="Semantic diagnostics")
    codegen_diagnostics: List[CodegenDiagnosticResponse] = Field(default_factory=list, description="Codegen diagnostics")


class CodegenStats(BaseModel):
    """Metrics regarding generated NeuroVM bytecode."""
    bytecode_instruction_count: int = Field(..., description="Total count of emitted NeuroVM instructions")
    ir_instruction_count: int = Field(..., description="Count of input optimized IR instructions")
    generation_time_ms: float = Field(..., description="Total code generation execution time in milliseconds")


class CodegenGenerateRequest(BaseModel):
    """Request payload for compiling NeuroLang source code into NeuroVM bytecode."""
    source_code: str = Field(..., description="NeuroLang source code to compile")
    optimization_level: str = Field("O1", description="Optimization level: 'O0', 'O1', or 'O2'")


class CodegenGenerateResponse(BaseModel):
    """Complete response payload containing generated NeuroVM bytecode and assembly text."""
    success: bool = Field(..., description="True if compilation and code generation succeeded without errors")
    optimization_level: str = Field(..., description="Optimization level applied to IR prior to code generation")
    original_tac: str = Field("", description="Raw Three-Address Code before optimization")
    optimized_tac: str = Field("", description="Optimized Three-Address Code translated into bytecode")
    bytecode_instructions: List[BytecodeInstructionResponse] = Field(default_factory=list, description="Sequential NeuroVM instructions")
    assembly_text: str = Field("", description="Complete NeuroVM program rendered as assembly text")
    instruction_count: int = Field(0, description="Total number of bytecode instructions emitted")
    stats: CodegenStats = Field(..., description="Code generation metrics")
    diagnostics: CodegenPipelineDiagnostics = Field(..., description="Diagnostics collected if any stage failed")
