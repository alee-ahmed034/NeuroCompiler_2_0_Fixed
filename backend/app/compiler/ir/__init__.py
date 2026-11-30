"""NeuroLang Intermediate Representation (IR) Three-Address Code (TAC) Subsystem."""

from app.compiler.ir.instruction import IROpcode, IRInstruction
from app.compiler.ir.temp_manager import TempManager
from app.compiler.ir.generator import IRGenerator

__all__ = [
    "IROpcode",
    "IRInstruction",
    "TempManager",
    "IRGenerator",
]
