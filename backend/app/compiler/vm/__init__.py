"""NeuroVM Virtual Machine Execution Engine package."""

from app.compiler.vm.errors import VMErrorCode, VMDiagnostic, VMRuntimeError
from app.compiler.vm.stack import OperandStack
from app.compiler.vm.frames import CallFrame, UNINITIALIZED
from app.compiler.vm.memory import MemoryManager
from app.compiler.vm.machine import (
    NeuroVM,
    VMStatus,
    VMTraceStep,
    parse_literal,
    format_print_value,
)
from app.compiler.vm.debugger import NeuroVMDebugger, VMDebugSnapshot

__all__ = [
    "NeuroVM",
    "NeuroVMDebugger",
    "VMDebugSnapshot",
    "VMStatus",
    "VMDiagnostic",
    "VMErrorCode",
    "VMRuntimeError",
    "VMTraceStep",
    "OperandStack",
    "MemoryManager",
    "CallFrame",
    "UNINITIALIZED",
    "parse_literal",
    "format_print_value",
]
