"""NeuroLang Token representation."""

from dataclasses import dataclass
from typing import Any, Optional, Dict
from app.compiler.lexer.token_types import TokenType, TokenCategory


@dataclass(frozen=True)
class Token:
    """Represents a discrete lexical token produced by the NeuroLang Lexer."""
    type: TokenType
    category: TokenCategory
    lexeme: str
    line: int
    column: int
    start_offset: int
    end_offset: int
    literal_value: Optional[Any] = None

    def to_dict(self) -> Dict[str, Any]:
        """Convert token to a dictionary suitable for JSON serialization."""
        return {
            "type": self.type.value,
            "category": self.category.value,
            "lexeme": self.lexeme,
            "line": self.line,
            "column": self.column,
            "start_offset": self.start_offset,
            "end_offset": self.end_offset,
            "literal_value": self.literal_value,
        }

    def __repr__(self) -> str:
        val_str = f", val={self.literal_value!r}" if self.literal_value is not None else ""
        return (
            f"Token({self.type.value}, '{self.lexeme}', "
            f"Ln {self.line}:{self.column}, [{self.start_offset}:{self.end_offset}]{val_str})"
        )
