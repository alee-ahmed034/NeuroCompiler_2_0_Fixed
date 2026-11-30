"""NeuroVM Main Execution Engine interpreting stack-based bytecode."""

import time
import math
from enum import Enum
from typing import List, Dict, Any, Optional, Set, Tuple, Callable
from dataclasses import dataclass, field

from app.core.config import settings
from app.compiler.codegen.opcode import NeuroVMOpcode
from app.compiler.codegen.instruction import BytecodeInstruction
from app.compiler.vm.errors import VMDiagnostic, VMErrorCode, VMRuntimeError
from app.compiler.vm.stack import OperandStack
from app.compiler.vm.memory import MemoryManager
from app.compiler.vm.frames import CallFrame, UNINITIALIZED


class VMStatus(str, Enum):
    """Execution status of the NeuroVM machine."""
    NOT_STARTED = "not_started"
    RUNNING = "running"
    COMPLETED = "completed"
    RUNTIME_ERROR = "runtime_error"
    LIMIT_EXCEEDED = "limit_exceeded"


@dataclass
class VMTraceStep:
    """Diagnostic trace record captured after executing a single bytecode step."""
    step: int
    instruction_pointer: int
    opcode: str
    operand: Optional[str]
    stack_after: List[Any]
    memory_changes: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "step": self.step,
            "instruction_pointer": self.instruction_pointer,
            "opcode": self.opcode,
            "operand": self.operand,
            "stack_after": self.stack_after,
            "memory_changes": self.memory_changes,
        }


def parse_literal(val: Optional[str]) -> Any:
    """Parse a textual constant operand into a typed Python value."""
    if val is None:
        return None
    val = val.strip()
    if val in ("true", "sach"):
        return True
    if val in ("false", "jhoot"):
        return False
    if val == "khaali":
        return None
    if (val.startswith('"') and val.endswith('"')) or (val.startswith("'") and val.endswith("'")):
        inner = val[1:-1]
        return (
            inner.replace("\\n", "\n")
            .replace("\\t", "\t")
            .replace("\\r", "\r")
            .replace('\\"', '"')
            .replace("\\'", "'")
        )
    try:
        return int(val)
    except ValueError:
        pass
    try:
        return float(val)
    except ValueError:
        pass
    return val


def format_print_value(val: Any) -> str:
    """Format runtime values for console output with NeuroLang conventions."""
    if val is None:
        return "khaali"
    if isinstance(val, bool):
        return "sach" if val else "jhoot"
    if isinstance(val, list):
        return "[" + ", ".join(format_print_value(v) for v in val) + "]"
    if isinstance(val, float):
        if val.is_integer():
            return f"{val:.1f}"
        return str(val)
    try:
        return str(val)
    except ValueError:
        return f"<integer with {val.bit_length()} bits: too large to print>"


class NeuroVM:
    """Stack-based virtual machine executing NeuroVM bytecode instructions."""

    MAX_RANGE_LEN = 1_000_000

    BUILTIN_NAMES = {
        "range",
        "lambai",
        "len",
        "qism",
        "qisam",
        "adad",
        "adad_banao",
        "ashariya",
        "ashariya_banao",
        "matn",
        "matn_banao",
        "bool",
        "bool_banao",
        "jodo",
        "shamil",
        "lo",
    }

    def __init__(
        self,
        instructions: List[BytecodeInstruction],
        max_steps: Optional[int] = None,
        trace_enabled: bool = False,
        max_trace_steps: int = 1000,
        max_call_depth: Optional[int] = None,
        inputs: Optional[List[str]] = None,
        input_provider: Optional[Callable[[str], str]] = None,
    ):
        self.instructions: List[BytecodeInstruction] = instructions
        self.ip: int = 0
        self.stack: OperandStack = OperandStack()
        resolved_depth = settings.MAX_CALL_DEPTH if max_call_depth is None else max_call_depth
        resolved_steps = settings.MAX_EXECUTION_STEPS if max_steps is None else max_steps
        self.memory: MemoryManager = MemoryManager(max_call_depth=resolved_depth)
        self.output: List[str] = []
        self._print_buffer: List[str] = []
        self.diagnostics: List[VMDiagnostic] = []
        self.status: VMStatus = VMStatus.NOT_STARTED
        self.step_count: int = 0
        self.max_steps: int = resolved_steps
        self.trace_enabled: bool = trace_enabled
        self.max_trace_steps: int = max_trace_steps
        self.trace: List[VMTraceStep] = []
        self.return_code: Optional[Any] = None
        self.execution_time_ms: float = 0.0
        self.inputs: List[str] = list(inputs) if inputs is not None else []
        self._input_cursor: int = 0
        self.input_provider: Optional[Callable[[str], str]] = input_provider

        # Jump targets and subroutine metadata
        self.label_map: Dict[str, int] = {}
        self.func_map: Dict[str, Dict[str, Any]] = {}
        self.toplevel_entry: Optional[Dict[str, Any]] = None
        self._index_program()

    def _index_program(self) -> None:
        """Scan instructions to map labels and function boundaries."""
        for idx, instr in enumerate(self.instructions):
            if instr.opcode == NeuroVMOpcode.LABEL and instr.operand:
                self.label_map[instr.operand] = idx

        # Function boundaries mapping
        open_funcs: List[Tuple[str, int, bool, List[str]]] = []
        for idx, instr in enumerate(self.instructions):
            if instr.opcode == NeuroVMOpcode.FUNC_BEGIN and instr.operand:
                is_top = bool(instr.metadata.get("is_toplevel"))
                params = list(instr.params) if instr.params else []
                open_funcs.append((instr.operand, idx, is_top, params))
            elif instr.opcode == NeuroVMOpcode.FUNC_END and instr.operand:
                fname = instr.operand
                for pos in range(len(open_funcs) - 1, -1, -1):
                    if open_funcs[pos][0] == fname:
                        _, entry_idx, is_top, params = open_funcs.pop(pos)
                        info = {"entry_ip": entry_idx, "end_ip": idx, "params": params}
                        if is_top:
                            self.toplevel_entry = info
                        else:
                            self.func_map[fname] = info
                        break

    def run(self) -> bool:
        """Execute the bytecode program until completion, error, or step limit."""
        start_time = time.perf_counter()
        self.status = VMStatus.RUNNING
        self.diagnostics.clear()
        self.output.clear()
        self._print_buffer.clear()
        self._input_cursor = 0
        self.trace.clear()
        self.step_count = 0
        self.return_code = None

        # Run top-level script block if present; never auto-run user-defined main().
        if self.toplevel_entry is not None:
            self.memory.enter_frame(func_name="main", return_ip=None, args=[], is_main=True)
            self.ip = self.toplevel_entry["entry_ip"] + 1
        else:
            self.ip = 0

        try:
            while self.status == VMStatus.RUNNING and 0 <= self.ip < len(self.instructions):
                self._execute_single_step()

            if self.status == VMStatus.RUNNING:
                self.status = VMStatus.COMPLETED

        except VMRuntimeError as err:
            self.status = VMStatus.RUNTIME_ERROR
            self.diagnostics.append(err.diagnostic)
        except Exception as exc:
            self.status = VMStatus.RUNTIME_ERROR
            current_instr = self.instructions[self.ip] if 0 <= self.ip < len(self.instructions) else None
            self.diagnostics.append(
                VMDiagnostic(
                    code=VMErrorCode.UNSUPPORTED_INSTRUCTION.value,
                    message=f"Internal VM runtime fault: {str(exc)}",
                    instruction_index=current_instr.index if current_instr else None,
                    line=current_instr.line if current_instr else None,
                    column=current_instr.column if current_instr else None,
                    context=f"exception:{type(exc).__name__}",
                )
            )

        self.execution_time_ms = round((time.perf_counter() - start_time) * 1000, 2)
        return self.status == VMStatus.COMPLETED

    def _execute_single_step(self) -> None:
        """Execute the single bytecode instruction at current IP."""
        if self.step_count >= self.max_steps:
            current_instr = self.instructions[self.ip] if 0 <= self.ip < len(self.instructions) else None
            self.status = VMStatus.LIMIT_EXCEEDED
            self.diagnostics.append(
                VMDiagnostic(
                    code=VMErrorCode.EXECUTION_LIMIT_EXCEEDED.value,
                    message=f"Execution step limit of {self.max_steps} instructions exceeded",
                    instruction_index=current_instr.index if current_instr else None,
                    line=current_instr.line if current_instr else None,
                    column=current_instr.column if current_instr else None,
                    context=f"max_steps:{self.max_steps}",
                )
            )
            return

        self.step_count += 1
        instr = self.instructions[self.ip]
        current_ip = self.ip

        # Tracing memory changes preparation
        var_to_watch: Optional[str] = None
        if instr.opcode in (NeuroVMOpcode.STORE, NeuroVMOpcode.DECLARE) and instr.operand:
            var_to_watch = instr.operand.split(",")[0].strip()

        # Execute opcode
        op = instr.opcode
        if op == NeuroVMOpcode.PUSH_CONST:
            self._exec_push_const(instr)
        elif op == NeuroVMOpcode.LOAD:
            self._exec_load(instr)
        elif op == NeuroVMOpcode.STORE:
            self._exec_store(instr)
        elif op == NeuroVMOpcode.DECLARE:
            self._exec_declare(instr)
        elif op == NeuroVMOpcode.ADD:
            self._exec_add(instr)
        elif op == NeuroVMOpcode.SUB:
            self._exec_sub(instr)
        elif op == NeuroVMOpcode.MUL:
            self._exec_mul(instr)
        elif op == NeuroVMOpcode.DIV:
            self._exec_div(instr)
        elif op == NeuroVMOpcode.FLOOR_DIV:
            self._exec_floor_div(instr)
        elif op == NeuroVMOpcode.MOD:
            self._exec_mod(instr)
        elif op == NeuroVMOpcode.NEG:
            self._exec_neg(instr)
        elif op == NeuroVMOpcode.CMP_EQ:
            self._exec_cmp_eq(instr)
        elif op == NeuroVMOpcode.CMP_NE:
            self._exec_cmp_ne(instr)
        elif op == NeuroVMOpcode.CMP_LT:
            self._exec_cmp_lt(instr)
        elif op == NeuroVMOpcode.CMP_LE:
            self._exec_cmp_le(instr)
        elif op == NeuroVMOpcode.CMP_GT:
            self._exec_cmp_gt(instr)
        elif op == NeuroVMOpcode.CMP_GE:
            self._exec_cmp_ge(instr)
        elif op == NeuroVMOpcode.AND:
            self._exec_and(instr)
        elif op == NeuroVMOpcode.OR:
            self._exec_or(instr)
        elif op == NeuroVMOpcode.NOT:
            self._exec_not(instr)
        elif op == NeuroVMOpcode.LABEL:
            self._exec_label(instr)
        elif op == NeuroVMOpcode.JUMP:
            self._exec_jump(instr)
        elif op == NeuroVMOpcode.JUMP_IF_FALSE:
            self._exec_jump_if_false(instr)
        elif op == NeuroVMOpcode.JUMP_IF_TRUE:
            self._exec_jump_if_true(instr)
        elif op == NeuroVMOpcode.FUNC_BEGIN:
            self._exec_func_begin(instr)
        elif op == NeuroVMOpcode.FUNC_END:
            self._exec_func_end(instr)
        elif op == NeuroVMOpcode.PARAM:
            self._exec_param(instr)
        elif op == NeuroVMOpcode.CALL:
            self._exec_call(instr)
        elif op == NeuroVMOpcode.RETURN:
            self._exec_return(instr)
        elif op == NeuroVMOpcode.PRINT:
            self._exec_print(instr)
        else:
            raise VMRuntimeError(
                VMDiagnostic(
                    code=VMErrorCode.UNSUPPORTED_INSTRUCTION.value,
                    message=f"Unsupported or unrecognized opcode '{op}'",
                    instruction_index=instr.index,
                    line=instr.line,
                    column=instr.column,
                    context=f"opcode:{op}",
                )
            )

        # Record trace step if enabled
        if self.trace_enabled and len(self.trace) < self.max_trace_steps:
            mem_changes: Dict[str, Any] = {}
            if var_to_watch:
                try:
                    val = self.memory.get_variable(var_to_watch)
                    mem_changes[var_to_watch] = val
                except VMRuntimeError:
                    pass
            self.trace.append(
                VMTraceStep(
                    step=self.step_count,
                    instruction_pointer=current_ip,
                    opcode=instr.opcode.value,
                    operand=instr.operand,
                    stack_after=self.stack.snapshot(),
                    memory_changes=mem_changes,
                )
            )

    # =========================================================================
    # Opcode Handlers
    # =========================================================================

    def _exec_push_const(self, instr: BytecodeInstruction) -> None:
        val = parse_literal(instr.operand)
        self.stack.push(val)
        self.ip += 1

    def _exec_load(self, instr: BytecodeInstruction) -> None:
        if not instr.operand:
            raise VMRuntimeError(
                VMDiagnostic(
                    code=VMErrorCode.UNDEFINED_VARIABLE.value,
                    message="LOAD instruction missing variable identifier operand",
                    instruction_index=instr.index,
                    line=instr.line,
                    column=instr.column,
                )
            )
        val = self.memory.get_variable(
            instr.operand,
            instruction_index=instr.index,
            line=instr.line,
            column=instr.column,
        )
        self.stack.push(val)
        self.ip += 1

    def _exec_store(self, instr: BytecodeInstruction) -> None:
        if not instr.operand:
            raise VMRuntimeError(
                VMDiagnostic(
                    code=VMErrorCode.UNDEFINED_VARIABLE.value,
                    message="STORE instruction missing variable identifier operand",
                    instruction_index=instr.index,
                    line=instr.line,
                    column=instr.column,
                )
            )
        val = self.stack.pop(instruction_index=instr.index, line=instr.line, column=instr.column)
        self.memory.set_variable(instr.operand, val)
        self.ip += 1

    def _exec_declare(self, instr: BytecodeInstruction) -> None:
        if not instr.operand:
            self.ip += 1
            return
        parts = [p.strip() for p in instr.operand.split(",")]
        name = parts[0]
        var_type = parts[1] if len(parts) > 1 else None
        is_global = (self.memory.current_frame() is None)
        self.memory.declare_variable(name, var_type=var_type, is_global=is_global)
        self.ip += 1

    def _exec_add(self, instr: BytecodeInstruction) -> None:
        b = self.stack.pop(instruction_index=instr.index, line=instr.line, column=instr.column)
        a = self.stack.pop(instruction_index=instr.index, line=instr.line, column=instr.column)
        if isinstance(a, bool) or isinstance(b, bool):
            res = int(a) + int(b)
        elif isinstance(a, int) and isinstance(b, int):
            res = a + b
        elif isinstance(a, str) or isinstance(b, str):
            res = str(a) + str(b)
        else:
            res = a + b
        self.stack.push(res)
        self.ip += 1

    def _exec_sub(self, instr: BytecodeInstruction) -> None:
        b = self.stack.pop(instruction_index=instr.index, line=instr.line, column=instr.column)
        a = self.stack.pop(instruction_index=instr.index, line=instr.line, column=instr.column)
        if isinstance(a, bool) or isinstance(b, bool):
            res = int(a) - int(b)
        elif isinstance(a, int) and isinstance(b, int):
            res = a - b
        else:
            res = a - b
        self.stack.push(res)
        self.ip += 1

    def _exec_mul(self, instr: BytecodeInstruction) -> None:
        b = self.stack.pop(instruction_index=instr.index, line=instr.line, column=instr.column)
        a = self.stack.pop(instruction_index=instr.index, line=instr.line, column=instr.column)
        if isinstance(a, bool) or isinstance(b, bool):
            res = int(a) * int(b)
        elif isinstance(a, int) and isinstance(b, int):
            res = a * b
        else:
            res = a * b
        self.stack.push(res)
        self.ip += 1

    def _exec_div(self, instr: BytecodeInstruction) -> None:
        b = self.stack.pop(instruction_index=instr.index, line=instr.line, column=instr.column)
        a = self.stack.pop(instruction_index=instr.index, line=instr.line, column=instr.column)
        if b == 0:
            raise VMRuntimeError(
                VMDiagnostic(
                    code=VMErrorCode.DIVISION_BY_ZERO.value,
                    message="Runtime error: division by zero",
                    instruction_index=instr.index,
                    line=instr.line,
                    column=instr.column,
                    context="divisor:0",
                )
            )
        res = a / b
        self.stack.push(res)
        self.ip += 1

    def _exec_floor_div(self, instr: BytecodeInstruction) -> None:
        b = self.stack.pop(instruction_index=instr.index, line=instr.line, column=instr.column)
        a = self.stack.pop(instruction_index=instr.index, line=instr.line, column=instr.column)
        if b == 0:
            raise VMRuntimeError(
                VMDiagnostic(
                    code=VMErrorCode.DIVISION_BY_ZERO.value,
                    message="Runtime error: division by zero",
                    instruction_index=instr.index,
                    line=instr.line,
                    column=instr.column,
                    context="divisor:0",
                )
            )
        res = a // b
        self.stack.push(res)
        self.ip += 1

    def _exec_mod(self, instr: BytecodeInstruction) -> None:
        b = self.stack.pop(instruction_index=instr.index, line=instr.line, column=instr.column)
        a = self.stack.pop(instruction_index=instr.index, line=instr.line, column=instr.column)
        if b == 0:
            raise VMRuntimeError(
                VMDiagnostic(
                    code=VMErrorCode.DIVISION_BY_ZERO.value,
                    message="Runtime error: modulo by zero",
                    instruction_index=instr.index,
                    line=instr.line,
                    column=instr.column,
                    context="divisor:0",
                )
            )
        # D3: floor modulo semantics everywhere (-7 % 3 == 2), matching interpreter & optimizer
        res = a % b
        self.stack.push(res)
        self.ip += 1

    def _exec_neg(self, instr: BytecodeInstruction) -> None:
        a = self.stack.pop(instruction_index=instr.index, line=instr.line, column=instr.column)
        if isinstance(a, bool):
            a = int(a)
        self.stack.push(-a)
        self.ip += 1

    def _exec_cmp_eq(self, instr: BytecodeInstruction) -> None:
        b = self.stack.pop(instruction_index=instr.index, line=instr.line, column=instr.column)
        a = self.stack.pop(instruction_index=instr.index, line=instr.line, column=instr.column)
        self.stack.push(a == b)
        self.ip += 1

    def _exec_cmp_ne(self, instr: BytecodeInstruction) -> None:
        b = self.stack.pop(instruction_index=instr.index, line=instr.line, column=instr.column)
        a = self.stack.pop(instruction_index=instr.index, line=instr.line, column=instr.column)
        self.stack.push(a != b)
        self.ip += 1

    def _exec_cmp_lt(self, instr: BytecodeInstruction) -> None:
        b = self.stack.pop(instruction_index=instr.index, line=instr.line, column=instr.column)
        a = self.stack.pop(instruction_index=instr.index, line=instr.line, column=instr.column)
        self.stack.push(a < b)
        self.ip += 1

    def _exec_cmp_le(self, instr: BytecodeInstruction) -> None:
        b = self.stack.pop(instruction_index=instr.index, line=instr.line, column=instr.column)
        a = self.stack.pop(instruction_index=instr.index, line=instr.line, column=instr.column)
        self.stack.push(a <= b)
        self.ip += 1

    def _exec_cmp_gt(self, instr: BytecodeInstruction) -> None:
        b = self.stack.pop(instruction_index=instr.index, line=instr.line, column=instr.column)
        a = self.stack.pop(instruction_index=instr.index, line=instr.line, column=instr.column)
        self.stack.push(a > b)
        self.ip += 1

    def _exec_cmp_ge(self, instr: BytecodeInstruction) -> None:
        b = self.stack.pop(instruction_index=instr.index, line=instr.line, column=instr.column)
        a = self.stack.pop(instruction_index=instr.index, line=instr.line, column=instr.column)
        self.stack.push(a >= b)
        self.ip += 1

    def _exec_and(self, instr: BytecodeInstruction) -> None:
        b = self.stack.pop(instruction_index=instr.index, line=instr.line, column=instr.column)
        a = self.stack.pop(instruction_index=instr.index, line=instr.line, column=instr.column)
        self.stack.push(bool(a) and bool(b))
        self.ip += 1

    def _exec_or(self, instr: BytecodeInstruction) -> None:
        b = self.stack.pop(instruction_index=instr.index, line=instr.line, column=instr.column)
        a = self.stack.pop(instruction_index=instr.index, line=instr.line, column=instr.column)
        self.stack.push(bool(a) or bool(b))
        self.ip += 1

    def _exec_not(self, instr: BytecodeInstruction) -> None:
        a = self.stack.pop(instruction_index=instr.index, line=instr.line, column=instr.column)
        self.stack.push(not bool(a))
        self.ip += 1

    def _exec_label(self, instr: BytecodeInstruction) -> None:
        self.ip += 1

    def _exec_jump(self, instr: BytecodeInstruction) -> None:
        target = instr.operand
        if not target or target not in self.label_map:
            raise VMRuntimeError(
                VMDiagnostic(
                    code=VMErrorCode.INVALID_JUMP_TARGET.value,
                    message=f"Jump instruction targets undefined or unresolved label '{target}'",
                    instruction_index=instr.index,
                    line=instr.line,
                    column=instr.column,
                    context=f"label:{target}",
                )
            )
        self.ip = self.label_map[target]

    def _exec_jump_if_false(self, instr: BytecodeInstruction) -> None:
        target = instr.operand
        cond = self.stack.pop(instruction_index=instr.index, line=instr.line, column=instr.column)
        if not target or target not in self.label_map:
            raise VMRuntimeError(
                VMDiagnostic(
                    code=VMErrorCode.INVALID_JUMP_TARGET.value,
                    message=f"Conditional jump targets undefined label '{target}'",
                    instruction_index=instr.index,
                    line=instr.line,
                    column=instr.column,
                    context=f"label:{target}",
                )
            )
        # In NeuroLang, false is False or 0
        if not cond or cond == 0:
            self.ip = self.label_map[target]
        else:
            self.ip += 1

    def _exec_jump_if_true(self, instr: BytecodeInstruction) -> None:
        target = instr.operand
        cond = self.stack.pop(instruction_index=instr.index, line=instr.line, column=instr.column)
        if not target or target not in self.label_map:
            raise VMRuntimeError(
                VMDiagnostic(
                    code=VMErrorCode.INVALID_JUMP_TARGET.value,
                    message=f"Conditional jump targets undefined label '{target}'",
                    instruction_index=instr.index,
                    line=instr.line,
                    column=instr.column,
                    context=f"label:{target}",
                )
            )
        # In NeuroLang, true is True or non-zero
        if cond and cond != 0:
            self.ip = self.label_map[target]
        else:
            self.ip += 1

    def _exec_func_begin(self, instr: BytecodeInstruction) -> None:
        fname = instr.operand or "func"
        frame = self.memory.current_frame()
        # If we entered via CALL (or top-level entering main), active frame matches fname
        if frame is not None and frame.func_name == fname:
            self.ip += 1
            return

        # Top-level execution reached a function definition without a call: skip user functions.
        if frame is None and bool(instr.metadata.get("is_toplevel")):
            self.memory.enter_frame(func_name=fname, return_ip=None, args=[], is_main=True)
            self.ip += 1
        elif frame is None and fname in self.func_map:
            self.ip = self.func_map[fname]["end_ip"] + 1
        else:
            self.ip += 1

    def _exec_func_end(self, instr: BytecodeInstruction) -> None:
        frame = self.memory.current_frame()
        if frame is not None and frame.func_name == instr.operand:
            # Implicit return at trailing function boundary
            self.memory.exit_frame()
            if frame.is_main or frame.return_ip is None:
                self.status = VMStatus.COMPLETED
                self.ip = len(self.instructions)
            else:
                self.ip = frame.return_ip
        else:
            self.ip += 1

    def _exec_param(self, instr: BytecodeInstruction) -> None:
        val = self.stack.pop(instruction_index=instr.index, line=instr.line, column=instr.column)
        self.memory.get_pending_args().append(val)
        self.ip += 1

    def _exec_call(self, instr: BytecodeInstruction) -> None:
        if not instr.operand:
            raise VMRuntimeError(
                VMDiagnostic(
                    code=VMErrorCode.INVALID_FUNCTION_CALL.value,
                    message="CALL instruction missing callee name and argument count",
                    instruction_index=instr.index,
                    line=instr.line,
                    column=instr.column,
                )
            )
        parts = [p.strip() for p in instr.operand.split(",")]
        func_name = parts[0]
        arg_count = int(parts[1]) if len(parts) > 1 else 0

        if func_name not in self.func_map:
            if func_name in self.BUILTIN_NAMES:
                pending = self.memory.get_pending_args()
                if len(pending) < arg_count:
                    raise VMRuntimeError(
                        VMDiagnostic(
                            code=VMErrorCode.INVALID_FUNCTION_CALL.value,
                            message=f"Built-in '{func_name}' expected {arg_count} arguments, got {len(pending)}",
                            instruction_index=instr.index,
                            line=instr.line,
                            column=instr.column,
                        )
                    )
                call_args = pending[-arg_count:] if arg_count > 0 else []
                if arg_count > 0:
                    del pending[-arg_count:]
                result = self._exec_builtin(func_name, call_args, instr)
                self.stack.push(result)
                self.ip += 1
                return
            raise VMRuntimeError(
                VMDiagnostic(
                    code=VMErrorCode.INVALID_FUNCTION_CALL.value,
                    message=f"Attempted to call undefined function '{func_name}'",
                    instruction_index=instr.index,
                    line=instr.line,
                    column=instr.column,
                    context=f"function:{func_name}",
                )
            )

        pending = self.memory.get_pending_args()
        if len(pending) < arg_count:
            raise VMRuntimeError(
                VMDiagnostic(
                    code=VMErrorCode.INVALID_FUNCTION_CALL.value,
                    message=f"Function '{func_name}' expected {arg_count} arguments, but only {len(pending)} passed",
                    instruction_index=instr.index,
                    line=instr.line,
                    column=instr.column,
                    context=f"expected:{arg_count},actual:{len(pending)}",
                )
            )

        expected_params = self.func_map[func_name].get("params", [])
        if arg_count != len(expected_params):
            raise VMRuntimeError(
                VMDiagnostic(
                    code=VMErrorCode.INVALID_FUNCTION_CALL.value,
                    message=f"Function '{func_name}' expected {len(expected_params)} arguments, got {arg_count}",
                    instruction_index=instr.index,
                    line=instr.line,
                    column=instr.column,
                    context=f"expected:{len(expected_params)},actual:{arg_count}",
                )
            )

        call_args = pending[-arg_count:] if arg_count > 0 else []
        if arg_count > 0:
            del pending[-arg_count:]

        # Enter new activation frame and bind arguments to parameter names
        new_frame = self.memory.enter_frame(
            func_name=func_name,
            return_ip=self.ip + 1,
            args=call_args,
            is_main=False,
            instruction_index=instr.index,
            line=instr.line,
            column=instr.column,
        )
        for pname, pval in zip(expected_params, call_args):
            new_frame.variables[pname] = pval
        # Transfer control to callee's first instruction following FUNC_BEGIN
        self.ip = self.func_map[func_name]["entry_ip"] + 1

    def _exec_return(self, instr: BytecodeInstruction) -> None:
        frame = self.memory.exit_frame()
        if frame is None:
            raise VMRuntimeError(
                VMDiagnostic(
                    code=VMErrorCode.INVALID_RETURN.value,
                    message="RETURN instruction executed without an active function call frame",
                    instruction_index=instr.index,
                    line=instr.line,
                    column=instr.column,
                )
            )

        if not self.stack.is_empty():
            self.return_code = self.stack.peek()

        if frame.is_main or frame.return_ip is None:
            # Terminating main program execution
            self.status = VMStatus.COMPLETED
            self.ip = len(self.instructions)
        else:
            self.ip = frame.return_ip

    def _exec_builtin(self, name: str, args: List[Any], instr: BytecodeInstruction) -> Any:
        def _err(code: str, msg: str) -> VMRuntimeError:
            return VMRuntimeError(
                VMDiagnostic(
                    code=code,
                    message=msg,
                    instruction_index=instr.index,
                    line=instr.line,
                    column=instr.column,
                    context=f"builtin:{name}",
                )
            )

        if name == "range":
            if not args or len(args) > 3 or not all(isinstance(a, int) and not isinstance(a, bool) for a in args):
                raise _err("R4003", "range() takes 1 to 3 adad (integer) arguments.")
            if len(args) == 3 and args[2] == 0:
                raise _err("R4003", "range() step must not be zero.")
            rng = range(*args)
            if len(rng) > self.MAX_RANGE_LEN:
                raise _err("R4005", f"range() too large ({len(rng)} items; limit {self.MAX_RANGE_LEN}).")
            return list(rng)

        if name in ("lambai", "len"):
            if len(args) != 1 or not isinstance(args[0], (list, str)):
                raise _err("R4003", "lambai() expects a fehrist (list) or matn (string).")
            return len(args[0])

        if name in ("adad", "adad_banao"):
            try:
                if isinstance(args[0], bool):
                    return 1 if args[0] else 0
                if isinstance(args[0], str) and "." in args[0]:
                    return int(float(args[0]))
                return int(args[0])
            except (ValueError, TypeError, IndexError):
                raw = args[0] if args else ""
                raise _err("R4003", f"Cannot convert '{raw}' to adad (integer).")

        if name in ("ashariya", "ashariya_banao"):
            try:
                return float(args[0])
            except (ValueError, TypeError, IndexError):
                raw = args[0] if args else ""
                raise _err("R4003", f"Cannot convert '{raw}' to ashariya (float).")

        if name in ("matn", "matn_banao"):
            return format_print_value(args[0]) if args else ""

        if name in ("bool", "bool_banao"):
            return bool(args[0]) if args else False

        if name in ("jodo", "shamil"):
            if len(args) < 2 or not isinstance(args[0], list):
                raise _err("R4003", "First argument of jodo() must be a fehrist (list).")
            args[0].append(args[1])
            return None

        if name in ("qism", "qisam"):
            v = args[0] if args else None
            if v is None:
                return "khaali"
            if isinstance(v, bool):
                return "bool"
            if isinstance(v, int):
                return "adad"
            if isinstance(v, float):
                return "ashariya"
            if isinstance(v, str):
                return "matn"
            if isinstance(v, list):
                return "fehrist"
            return "unknown"

        if name == "lo":
            prompt_str = format_print_value(args[0]) if (args and args[0] is not None) else ""
            if prompt_str:
                self.output.append(prompt_str)
            if self.input_provider is not None:
                return str(self.input_provider(prompt_str))
            if self._input_cursor < len(self.inputs):
                val = str(self.inputs[self._input_cursor])
                self._input_cursor += 1
                return val
            return ""

        raise _err("R4002", f"Unknown built-in '{name}'.")

    def _exec_print(self, instr: BytecodeInstruction) -> None:
        val = self.stack.pop(instruction_index=instr.index, line=instr.line, column=instr.column)
        formatted_val = format_print_value(val)
        if instr.operand == "join":
            self._print_buffer.append(formatted_val)
        elif self._print_buffer:
            self._print_buffer.append(formatted_val)
            self.output.append(" ".join(self._print_buffer))
            self._print_buffer.clear()
        else:
            self.output.append(formatted_val)
        self.ip += 1
