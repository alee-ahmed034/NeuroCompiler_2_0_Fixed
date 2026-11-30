"""Pydantic models for Parser API request and response serialization."""

from typing import List, Optional, Any, Dict
from pydantic import BaseModel, Field


class SyntaxErrorResponse(BaseModel):
    """Structured syntax diagnostic emitted by the parser."""
    code: str = Field(..., description="Standardized syntax error code, e.g., P2001, P2002")
    message: str = Field(..., description="Human-readable explanation of the syntax fault")
    line: int = Field(..., description="1-based line number of the error")
    column: int = Field(..., description="1-based column number of the error")
    actual_token: Optional[str] = Field(None, description="The actual token or character encountered")
    expected_token: Optional[str] = Field(None, description="The expected token or grammatical construct")
    start_offset: Optional[int] = Field(None, description="0-based character start offset")
    end_offset: Optional[int] = Field(None, description="0-based character end offset")
    severity: str = Field("error", description="Diagnostic severity: error or warning")


class ParserStats(BaseModel):
    """Metrics about the parsing process and resulting AST."""
    total_tokens: int = Field(..., description="Total tokens scanned by lexer")
    ast_nodes: int = Field(..., description="Total count of AST nodes generated")
    declarations_count: int = Field(..., description="Number of top-level declarations")


class ParserParseRequest(BaseModel):
    """Request payload for source code parsing."""
    source_code: str = Field(..., description="NeuroLang source code to parse into an AST")


class ParserParseResponse(BaseModel):
    """Complete parsing response payload containing the AST and syntax diagnostics."""
    success: bool = Field(..., description="True if source code parsed without syntax errors")
    ast: Optional[Dict[str, Any]] = Field(None, description="Serialized Abstract Syntax Tree root")
    errors: List[SyntaxErrorResponse] = Field(default_factory=list, description="Catalog of syntax diagnostics")
    error_count: int = Field(..., description="Total count of syntax errors detected")
    statistics: ParserStats = Field(..., description="Parsing text and tree metrics")
