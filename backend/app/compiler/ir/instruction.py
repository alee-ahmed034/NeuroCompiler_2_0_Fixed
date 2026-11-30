"""Intermediate Representation (IR) Instruction and Opcode definitions for NeuroLang."""

from dataclasses import dataclass
from enum import Enum
from typing import Optional, Dict, Any, List


class IROpcode(str, Enum):
    """Opcode enumerations for Three-Address Code (TAC) instructions."""
    ASSIGN = "ASSIGN"
    BINARY_OP = "BINARY_OP"
    UNARY_OP = "UNARY_OP"
    LABEL = "LABEL"
    JUMP = "JUMP"
    CONDITIONAL_JUMP = "CONDITIONAL_JUMP"
    FUNCTION_BEGIN = "FUNCTION_BEGIN"
    FUNCTION_END = "FUNCTION_END"
    PARAM = "PARAM"
    CALL = "CALL"
    RETURN = "RETURN"
    PRINT = "PRINT"
    DECLARE = "DECLARE"


@dataclass
class IRInstruction:
    """Represents a single Three-Address Code (TAC) intermediate representation instruction."""
    id: int
    opcode: IROpcode
    destination: Optional[str] = None
    operand1: Optional[str] = None
    operand2: Optional[str] = None
    operator: Optional[str] = None
    label: Optional[str] = None
    line: Optional[int] = None
    column: Optional[int] = None
    metadata: Optional[Dict[str, Any]] = None
    params: Optional[List[str]] = None

    def to_tac(self) -> str:
        """Render the instruction in human-readable Three-Address Code (TAC) string format."""
        op = self.opcode

        if op == IROpcode.LABEL:
            return f"LABEL {self.label}"

        elif op == IROpcode.JUMP:
            return f"GOTO {self.label}"

        elif op == IROpcode.CONDITIONAL_JUMP:
            branch_op = self.operator or "IF_FALSE"
            return f"{branch_op} {self.operand1} GOTO {self.label}"

        elif op == IROpcode.ASSIGN:
            return f"{self.destination} = {self.operand1}"

        elif op == IROpcode.BINARY_OP:
            return f"{self.destination} = {self.operand1} {self.operator} {self.operand2}"

        elif op == IROpcode.UNARY_OP:
            return f"{self.destination} = {self.operator} {self.operand1}"

        elif op == IROpcode.FUNCTION_BEGIN:
            target = self.label or self.destination or self.operand1 or "func"
            return f"FUNC_BEGIN {target}"

        elif op == IROpcode.FUNCTION_END:
            target = self.label or self.destination or self.operand1 or "func"
            return f"FUNC_END {target}"

        elif op == IROpcode.PARAM:
            return f"PARAM {self.operand1}"

        elif op == IROpcode.CALL:
            arg_count = self.operand2 if self.operand2 is not None else 0
            if self.destination:
                return f"{self.destination} = CALL {self.operand1}, {arg_count}"
            return f"CALL {self.operand1}, {arg_count}"

        elif op == IROpcode.RETURN:
            if self.operand1 is not None:
                return f"RETURN {self.operand1}"
            return "RETURN"

        elif op == IROpcode.PRINT:
            return f"PRINT {self.operand1}"

        elif op == IROpcode.DECLARE:
            type_str = f", {self.operand1}" if self.operand1 else ""
            return f"DECLARE {self.destination}{type_str}"

        return f"; Unknown IR instruction {self.opcode}"

    def to_dict(self) -> Dict[str, Any]:
        """Serialize instruction to dictionary for API delivery."""
        return {
            "id": self.id,
            "opcode": self.opcode.value,
            "destination": self.destination,
            "operand1": self.operand1,
            "operand2": self.operand2,
            "operator": self.operator,
            "label": self.label,
            "line": self.line,
            "column": self.column,
            "tac": self.to_tac(),
            "metadata": self.metadata or {},
        }

    def __repr__(self) -> str:
        return f"[{self.id:04d}] {self.to_tac()}"
