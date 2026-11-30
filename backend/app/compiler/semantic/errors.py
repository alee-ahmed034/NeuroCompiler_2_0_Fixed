"""Structured Semantic Diagnostics and Error Definitions for NeuroLang 2.0."""

from dataclasses import dataclass
from enum import Enum
from typing import Optional, Dict, Any


class SemanticErrorCode(str, Enum):
    """Standardized semantic diagnostic codes (S3000 series)."""
    UNDECLARED_IDENTIFIER = "S3001"
    DUPLICATE_DECLARATION = "S3002"
    TYPE_MISMATCH = "S3003"
    INVALID_OPERAND_TYPES = "S3004"
    INVALID_ASSIGNMENT_TARGET = "S3005"
    INVALID_FUNCTION_CALL = "S3006"
    ARGUMENT_COUNT_MISMATCH = "S3007"
    INVALID_RETURN_USAGE = "S3008"
    INVALID_LOOP_CONTROL = "S3009"
    INVALID_INDEXING = "S3010"
    UNINITIALIZED_VARIABLE = "S3012"
    INVALID_IMPORT_MODULE = "S3013"
    CIRCULAR_IMPORT = "S3014"
    UNREACHABLE_CODE = "S3015"
    DIVISION_BY_ZERO_WARNING = "S3016"


@dataclass(frozen=True)
class SemanticError:
    """Represents a structured semantic fault identified during semantic analysis."""
    code: str
    message: str
    line: int
    column: int
    start_offset: Optional[int] = None
    end_offset: Optional[int] = None
    severity: str = "error"
    context: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "code": self.code,
            "message": self.message,
            "line": self.line,
            "column": self.column,
            "start_offset": self.start_offset,
            "end_offset": self.end_offset,
            "severity": self.severity,
            "context": self.context,
        }

    def __repr__(self) -> str:
        ctx = f", context='{self.context}'" if self.context else ""
        return f"SemanticError({self.code}: {self.message} at Ln {self.line}:{self.column}{ctx})"
