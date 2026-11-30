"""NeuroVM Runtime Diagnostic Codes and Error Definitions."""

from enum import Enum
from dataclasses import dataclass
from typing import Optional, Dict, Any


class VMErrorCode(str, Enum):
    """Structured runtime diagnostic error codes for NeuroVM."""
    DIVISION_BY_ZERO = "R6001"           # Division or modulo by zero
    UNDEFINED_VARIABLE = "R6002"         # Accessing undefined or uninitialized variable
    STACK_UNDERFLOW = "R6003"            # Attempted pop/peek from empty operand stack
    INVALID_JUMP_TARGET = "R6004"        # Jump to unresolved label or target instruction
    INVALID_FUNCTION_CALL = "R6005"      # Call to undefined function or argument count mismatch
    INVALID_RETURN = "R6006"             # Return executed without an active call frame
    EXECUTION_LIMIT_EXCEEDED = "R6007"   # Instruction step counter exceeded max_steps limit
    UNSUPPORTED_INSTRUCTION = "R6008"    # Unrecognized or unimplemented bytecode opcode
    CALL_STACK_OVERFLOW = "R6009"        # Call frame recursion depth exceeded maximum limit


# Explicit mapping from NeuroVM R6xxx codes to canonical NeuroLang R4xxx runtime codes
VM_TO_RUNTIME_ERROR_CODE: Dict[str, str] = {
    VMErrorCode.DIVISION_BY_ZERO.value: "R4001",
    VMErrorCode.UNDEFINED_VARIABLE.value: "R4002",
    VMErrorCode.INVALID_FUNCTION_CALL.value: "R4002",
    VMErrorCode.EXECUTION_LIMIT_EXCEEDED.value: "R4005",
    VMErrorCode.CALL_STACK_OVERFLOW.value: "R4005",
}


def canonical_runtime_error_code(code: Optional[str]) -> Optional[str]:
    """Map a VM R6xxx error code to its canonical NeuroLang R4xxx equivalent."""
    if code is None:
        return None
    return VM_TO_RUNTIME_ERROR_CODE.get(code, code)


@dataclass
class VMDiagnostic:
    """Represents a structured runtime diagnostic emitted by NeuroVM."""
    code: str
    message: str
    instruction_index: Optional[int] = None
    source_ir_id: Optional[int] = None
    line: Optional[int] = None
    column: Optional[int] = None
    severity: str = "error"
    context: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        """Convert diagnostic to dictionary for API serialization."""
        return {
            "code": self.code,
            "message": self.message,
            "instruction_index": self.instruction_index,
            "source_ir_id": self.source_ir_id,
            "line": self.line,
            "column": self.column,
            "severity": self.severity,
            "context": self.context,
        }


class VMRuntimeError(Exception):
    """Exception raised internally during bytecode execution to halt the machine safely."""
    def __init__(self, diagnostic: VMDiagnostic):
        super().__init__(diagnostic.message)
        self.diagnostic = diagnostic
