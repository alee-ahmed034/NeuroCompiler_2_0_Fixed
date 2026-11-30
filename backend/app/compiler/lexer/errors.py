"""Structured Lexical Diagnostics and Error Catalog for NeuroLang 2.0."""

from dataclasses import dataclass
from enum import Enum
from typing import Optional, Dict, Any


class LexicalErrorCode(str, Enum):
    """Standardized lexical diagnostic codes (E1000 series)."""
    INVALID_CHARACTER = "E1001"
    UNTERMINATED_STRING = "E1002"
    UNTERMINATED_BLOCK_COMMENT = "E1003"
    INVALID_ESCAPE_SEQUENCE = "E1007"
    MALFORMED_NUMBER = "E1008"
    INCONSISTENT_INDENTATION = "E1009"
    UNEXPECTED_INDENTATION = "E1010"
    INVALID_DEDENTATION = "E1011"
    MIXED_TABS_AND_SPACES = "E1012"


@dataclass(frozen=True)
class LexicalError:
    """Represents a structured error diagnosed during the lexical analysis stage."""
    code: str
    message: str
    line: int
    column: int
    lexeme: Optional[str] = None
    start_offset: Optional[int] = None
    end_offset: Optional[int] = None
    severity: str = "error"

    def to_dict(self) -> Dict[str, Any]:
        """Convert diagnostic to dictionary for JSON serialization."""
        return {
            "code": self.code,
            "message": self.message,
            "line": self.line,
            "column": self.column,
            "lexeme": self.lexeme,
            "start_offset": self.start_offset,
            "end_offset": self.end_offset,
            "severity": self.severity,
        }

    def __repr__(self) -> str:
        lex = f", lexeme={self.lexeme!r}" if self.lexeme is not None else ""
        return (
            f"LexicalError({self.code}: {self.message} at Ln {self.line}:{self.column}{lex})"
        )
