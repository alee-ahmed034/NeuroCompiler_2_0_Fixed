"""NeuroVM Bytecode Instruction representation."""

from dataclasses import dataclass, field
from typing import Optional, Dict, Any, List
from app.compiler.codegen.opcode import NeuroVMOpcode


@dataclass
class BytecodeInstruction:
    """Represents a single executable NeuroVM stack-machine bytecode instruction."""
    index: int
    opcode: NeuroVMOpcode
    operand: Optional[str] = None
    source_ir_id: Optional[int] = None
    line: Optional[int] = None
    column: Optional[int] = None
    comment: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    params: Optional[List[str]] = None

    def to_asm(self) -> str:
        """Render the instruction in clean NeuroVM assembly format."""
        if self.operand is not None:
            text = f"{self.opcode.value} {self.operand}"
        else:
            text = f"{self.opcode.value}"

        if self.comment:
            text = f"{text:<28} ; {self.comment}"
        return text

    def to_dict(self) -> Dict[str, Any]:
        """Convert bytecode instruction to dictionary for API serialization."""
        return {
            "index": self.index,
            "opcode": self.opcode.value,
            "operand": self.operand,
            "source_ir_id": self.source_ir_id,
            "line": self.line,
            "column": self.column,
            "asm": self.to_asm(),
            "comment": self.comment,
        }

    def __repr__(self) -> str:
        return f"[{self.index:04d}] {self.to_asm()}"
