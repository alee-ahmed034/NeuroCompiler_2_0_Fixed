"""Structured diagnostics for NeuroVM code generation faults."""

from dataclasses import dataclass
from enum import Enum
from typing import Optional, Dict, Any


class CodegenErrorCode(str, Enum):
    """Standardized code generation diagnostic codes (G5000 series)."""
    UNSUPPORTED_IR_INSTRUCTION = "G5001"
    INVALID_JUMP_TARGET = "G5002"
    INVALID_FUNCTION_STRUCTURE = "G5003"
    INVALID_OPERAND_STRUCTURE = "G5004"


@dataclass(frozen=True)
class CodegenDiagnostic:
    """Represents a diagnostic event detected during IR-to-bytecode code generation."""
    code: str
    message: str
    instruction_id: Optional[int] = None
    line: Optional[int] = None
    column: Optional[int] = None
    severity: str = "error"
    context: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        """Convert diagnostic to dictionary for JSON serialization."""
        return {
            "code": self.code,
            "message": self.message,
            "instruction_id": self.instruction_id,
            "line": self.line,
            "column": self.column,
            "severity": self.severity,
            "context": self.context,
        }

    def __repr__(self) -> str:
        ctx = f", context='{self.context}'" if self.context else ""
        return f"CodegenDiagnostic({self.code}: {self.message}{ctx})"
