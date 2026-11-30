"""Pydantic models for Intermediate Representation (IR) API request and response serialization."""

from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field
from app.schemas.lexer import LexicalErrorResponse
from app.schemas.parser import SyntaxErrorResponse
from app.schemas.semantic import SemanticErrorResponse


class IRInstructionResponse(BaseModel):
    """Structured representation of a single Three-Address Code (TAC) instruction."""
    id: int = Field(..., description="Unique sequential instruction ID")
    opcode: str = Field(..., description="Instruction opcode (e.g., ASSIGN, BINARY_OP, JUMP)")
    destination: Optional[str] = Field(None, description="Result destination identifier or temporary")
    operand1: Optional[str] = Field(None, description="First source operand or parameter")
    operand2: Optional[str] = Field(None, description="Second source operand or argument count")
    operator: Optional[str] = Field(None, description="Operator symbol (+, -, *, IF_FALSE, etc.)")
    label: Optional[str] = Field(None, description="Target label name for branches and jumps")
    line: Optional[int] = Field(None, description="Source line number")
    column: Optional[int] = Field(None, description="Source column number")
    tac: str = Field(..., description="Human-readable TAC string")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Supplementary compilation metadata")


class IRStats(BaseModel):
    """Metrics regarding generated intermediate representation."""
    instruction_count: int = Field(..., description="Total count of generated IR instructions")
    temporary_count: int = Field(..., description="Total unique temporary variables allocated")
    label_count: int = Field(..., description="Total unique control-flow labels established")
    generation_time_ms: float = Field(..., description="Total pipeline execution time in milliseconds")


class IRDiagnostics(BaseModel):
    """Collection of any diagnostics reported by preceding compiler stages when compilation halts."""
    lexical_errors: List[LexicalErrorResponse] = Field(default_factory=list, description="Lexer diagnostics")
    syntax_errors: List[SyntaxErrorResponse] = Field(default_factory=list, description="Parser diagnostics")
    semantic_errors: List[SemanticErrorResponse] = Field(default_factory=list, description="Semantic diagnostics")


class IRGenerateRequest(BaseModel):
    """Request payload for compiling NeuroLang source code into IR."""
    source_code: str = Field(..., description="NeuroLang source code to translate into Three-Address Code")


class IRGenerateResponse(BaseModel):
    """Complete response payload containing generated TAC instructions and compilation statistics."""
    success: bool = Field(..., description="True if source code passed lexical, syntax, and semantic checks and generated IR")
    instructions: List[IRInstructionResponse] = Field(default_factory=list, description="List of sequential TAC instructions")
    tac_text: str = Field("", description="Full program rendered as human-readable Three-Address Code text")
    stats: IRStats = Field(..., description="IR metrics")
    diagnostics: IRDiagnostics = Field(..., description="Compilation diagnostics if errors prevented IR generation")
