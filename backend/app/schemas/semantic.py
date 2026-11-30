"""Pydantic models for Semantic Analyzer API request and response serialization."""

from typing import List, Optional, Any, Dict
from pydantic import BaseModel, Field
from app.schemas.parser import SyntaxErrorResponse


class SemanticErrorResponse(BaseModel):
    """Structured semantic diagnostic emitted by the semantic analyzer."""
    code: str = Field(..., description="Standardized semantic error code, e.g., S3001, S3002")
    message: str = Field(..., description="Human-readable explanation of the semantic fault")
    line: int = Field(..., description="1-based line number of the error")
    column: int = Field(..., description="1-based column number of the error")
    start_offset: Optional[int] = Field(None, description="0-based character start offset")
    end_offset: Optional[int] = Field(None, description="0-based character end offset")
    severity: str = Field("error", description="Diagnostic severity: error or warning")
    context: Optional[str] = Field(None, description="Additional contextual information")


class SymbolResponse(BaseModel):
    """Metadata for a resolved identifier stored in the symbol table."""
    name: str = Field(..., description="Identifier name")
    symbol_type: str = Field(..., description="Data type of the symbol")
    kind: str = Field(..., description="Classification: variable, parameter, or function")
    line: int = Field(..., description="Declaration line number")
    column: int = Field(..., description="Declaration column number")
    start_offset: int = Field(..., description="0-based start offset")
    end_offset: int = Field(..., description="0-based end offset")
    scope_id: int = Field(..., description="ID of scope in which symbol is declared")
    scope_name: str = Field(..., description="Name of the declaring scope")
    is_initialized: bool = Field(False, description="Whether symbol has been assigned an initial value")
    parameters: Optional[List[Dict[str, Any]]] = Field(None, description="Parameter list for function symbols")
    return_type: Optional[str] = Field(None, description="Return type for function symbols")


class ScopeResponse(BaseModel):
    """Metadata for a lexical scope in the scope hierarchy."""
    scope_id: int = Field(..., description="Unique ID of the scope")
    name: str = Field(..., description="Descriptive name of the scope")
    parent_id: Optional[int] = Field(None, description="Parent scope ID, or None for global scope")
    symbols: List[str] = Field(default_factory=list, description="List of symbol names defined in this scope")


class SymbolTableResponse(BaseModel):
    """Complete symbol table hierarchy containing scopes and symbol metadata."""
    scopes: List[ScopeResponse] = Field(default_factory=list, description="All scopes in the program")
    symbols: List[SymbolResponse] = Field(default_factory=list, description="All symbols declared in the program")


class SemanticStats(BaseModel):
    """Metrics regarding semantic analysis and symbol resolution."""
    symbols_count: int = Field(..., description="Total symbols registered across all scopes")
    scopes_count: int = Field(..., description="Total lexical scopes established")
    syntax_errors_count: int = Field(..., description="Count of syntax errors encountered")
    semantic_errors_count: int = Field(..., description="Count of semantic errors detected")
    analysis_time_ms: float = Field(..., description="Execution time of analysis in milliseconds")


class SemanticAnalyzeRequest(BaseModel):
    """Request payload for semantic analysis of NeuroLang source code."""
    source_code: str = Field(..., description="NeuroLang source code to analyze")
    project_files: Optional[Dict[str, str]] = Field(None, description="Optional multi-file project map for 'shamil' imports")
    current_file: Optional[str] = Field(None, description="Current active file path")


class SemanticAnalyzeResponse(BaseModel):
    """Complete response payload containing semantic diagnostics and symbol table."""
    success: bool = Field(..., description="True if no lexical, syntax, or semantic errors were found")
    syntax_errors: List[SyntaxErrorResponse] = Field(default_factory=list, description="Syntax/lexical diagnostics if parsing failed")
    semantic_errors: List[SemanticErrorResponse] = Field(default_factory=list, description="Semantic diagnostics")
    symbol_table: SymbolTableResponse = Field(..., description="Symbol table metadata")
    stats: SemanticStats = Field(..., description="Semantic and symbol metrics")
