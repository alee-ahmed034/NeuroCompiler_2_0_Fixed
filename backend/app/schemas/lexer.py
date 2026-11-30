"""Pydantic models for Lexer API request and response serialization."""

from typing import List, Optional, Any
from pydantic import BaseModel, Field


class TokenResponse(BaseModel):
    """Token representation serialized for API consumers."""
    type: str = Field(..., description="Specific token type, e.g., KEYWORD_INT, IDENTIFIER, PLUS")
    category: str = Field(..., description="Broad lexical category, e.g., KEYWORD, OPERATOR, LITERAL")
    lexeme: str = Field(..., description="The exact character sequence from the source code")
    line: int = Field(..., description="1-based line number where the token begins")
    column: int = Field(..., description="1-based column number where the token begins")
    start_offset: int = Field(..., description="0-based character offset where token begins in source")
    end_offset: int = Field(..., description="0-based character offset where token ends in source")
    literal_value: Optional[Any] = Field(None, description="Parsed value for literals (int, float, bool, str)")


class LexicalErrorResponse(BaseModel):
    """Structured lexical diagnostic emitted by the scanner."""
    code: str = Field(..., description="Standardized error code, e.g., E1001, E1002")
    message: str = Field(..., description="Human-readable explanation of the lexical fault")
    line: int = Field(..., description="1-based line number of the faulty lexeme")
    column: int = Field(..., description="1-based column number of the faulty lexeme")
    lexeme: Optional[str] = Field(None, description="Faulty character or snippet if available")
    start_offset: Optional[int] = Field(None, description="0-based character offset of the fault")
    end_offset: Optional[int] = Field(None, description="0-based character offset end of the fault")
    severity: str = Field("error", description="Diagnostic severity: error or warning")


class SourceStats(BaseModel):
    """Statistics about the input source code."""
    total_lines: int = Field(..., description="Number of lines in the input text")
    total_characters: int = Field(..., description="Total character count")
    non_whitespace_characters: int = Field(..., description="Character count excluding spaces and newlines")


class LexerAnalyzeRequest(BaseModel):
    """Request payload for lexical analysis."""
    source_code: str = Field(..., description="NeuroLang source code to tokenize")


class LexerAnalyzeResponse(BaseModel):
    """Complete lexical analysis response payload."""
    success: bool = Field(..., description="True if code contains zero lexical errors, False otherwise")
    tokens: List[TokenResponse] = Field(default_factory=list, description="Array of sequential tokens")
    token_count: int = Field(..., description="Number of tokens identified (excluding comments/whitespace)")
    errors: List[LexicalErrorResponse] = Field(default_factory=list, description="Catalog of lexical diagnostics")
    error_count: int = Field(..., description="Total count of lexical errors detected")
    source_stats: SourceStats = Field(..., description="Source code text metrics")
