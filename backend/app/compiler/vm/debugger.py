"""NeuroVM Debugger Session managing reversible execution and snapshots."""

from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional, Set
from app.compiler.codegen.instruction import BytecodeInstruction
from app.compiler.vm.machine import NeuroVM, VMStatus
from app.compiler.vm.errors import VMDiagnostic, VMRuntimeError, VMErrorCode


@dataclass
class VMDebugSnapshot:
    """Exact snapshot of the machine state at a specific execution step."""
    step: int
    ip: int
    instruction: Optional[Dict[str, Any]]
    stack: List[Any]
    memory: Dict[str, Any]
    call_stack: List[Dict[str, Any]]
    output: List[str]
    status: str
    return_code: Optional[Any] = None
    diagnostics: List[Dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "step": self.step,
            "ip": self.ip,
            "instruction": self.instruction,
            "stack": self.stack,
            "memory": self.memory,
            "call_stack": self.call_stack,
            "output": self.output,
            "status": self.status,
            "return_code": self.return_code,
            "diagnostics": self.diagnostics,
        }


class NeuroVMDebugger:
    """Manages interactive, reversible step-through execution of NeuroVM bytecode."""

    def __init__(
        self,
        instructions: List[BytecodeInstruction],
        max_steps: int = 5000,
        breakpoints: Optional[Set[int]] = None,
        line_breakpoints: Optional[Set[int]] = None,
    ):
        self.instructions: List[BytecodeInstruction] = instructions
        self.max_steps: int = max_steps
        self.breakpoints: Set[int] = set(breakpoints or [])
        self.line_breakpoints: Set[int] = set(line_breakpoints or [])
        self.vm: NeuroVM = NeuroVM(instructions, max_steps=max_steps, trace_enabled=True)
        self.history: List[VMDebugSnapshot] = []
        self._current_step_index: int = 0
        self._init_vm_state()

    def _init_vm_state(self) -> None:
        """Initialize VM starting pointer and create initial step 0 snapshot."""
        self.vm.status = VMStatus.RUNNING
        self.vm.diagnostics.clear()
        self.vm.output.clear()
        self.vm.trace.clear()
        self.vm.step_count = 0
        self.vm.return_code = None

        if "main" in self.vm.func_map:
            first_func_ip = min(f["entry_ip"] for f in self.vm.func_map.values())
            if first_func_ip > 0:
                self.vm.ip = 0
            else:
                main_info = self.vm.func_map["main"]
                self.vm.memory.enter_frame(func_name="main", return_ip=None, args=[], is_main=True)
                self.vm.ip = main_info["entry_ip"] + 1
        else:
            self.vm.ip = 0

        # Record step 0 snapshot before executing first instruction
        self.history = [self._capture_current_snapshot()]
        self._current_step_index = 0

    def _capture_current_snapshot(self) -> VMDebugSnapshot:
        """Capture the machine's current state."""
        instr_dict = None
        if 0 <= self.vm.ip < len(self.instructions):
            instr_dict = self.instructions[self.vm.ip].to_dict()

        # Call stack snapshots
        call_stack_snaps = []
        for frame in self.vm.memory.call_stack:
            call_stack_snaps.append(frame.snapshot())

        diag_dicts = []
        for d in self.vm.diagnostics:
            diag_dicts.append({
                "code": d.code,
                "message": d.message,
                "instruction_index": d.instruction_index,
                "line": d.line,
                "column": d.column,
                "severity": d.severity,
                "context": d.context,
            })

        return VMDebugSnapshot(
            step=self.vm.step_count,
            ip=self.vm.ip,
            instruction=instr_dict,
            stack=self.vm.stack.snapshot(),
            memory=self.vm.memory.snapshot(),
            call_stack=call_stack_snaps,
            output=list(self.vm.output),
            status=self.vm.status.value,
            return_code=self.vm.return_code,
            diagnostics=diag_dicts,
        )

    def is_at_breakpoint(self) -> bool:
        """Check if current instruction matches an instruction index or source line breakpoint."""
        if not (0 <= self.vm.ip < len(self.instructions)):
            return False
        instr = self.instructions[self.vm.ip]
        if instr.index in self.breakpoints:
            return True
        if instr.line is not None and instr.line in self.line_breakpoints:
            return True
        return False

    def step_forward(self) -> VMDebugSnapshot:
        """Execute exactly one instruction and record the new state snapshot."""
        if self.vm.status != VMStatus.RUNNING or not (0 <= self.vm.ip < len(self.instructions)):
            # If already halted/completed, return current snapshot
            return self.history[-1]

        try:
            self.vm._execute_single_step()
            if self.vm.status == VMStatus.RUNNING and not (0 <= self.vm.ip < len(self.instructions)):
                self.vm.status = VMStatus.COMPLETED
        except VMRuntimeError as err:
            self.vm.status = VMStatus.RUNTIME_ERROR
            self.vm.diagnostics.append(err.diagnostic)
        except Exception as exc:
            self.vm.status = VMStatus.RUNTIME_ERROR
            current_instr = self.instructions[self.vm.ip] if 0 <= self.vm.ip < len(self.instructions) else None
            self.vm.diagnostics.append(
                VMDiagnostic(
                    code=VMErrorCode.UNSUPPORTED_INSTRUCTION.value,
                    message=f"Internal VM runtime fault: {str(exc)}",
                    instruction_index=current_instr.index if current_instr else None,
                    line=current_instr.line if current_instr else None,
                    column=current_instr.column if current_instr else None,
                    context=f"exception:{type(exc).__name__}",
                )
            )

        snap = self._capture_current_snapshot()
        self.history.append(snap)
        self._current_step_index = len(self.history) - 1
        return snap

    def step_all(self, max_run_steps: Optional[int] = None) -> List[VMDebugSnapshot]:
        """Execute instructions continuously until program halts, breakpoint hit, or limit reached."""
        limit = max_run_steps or self.max_steps
        executed = 0

        while self.vm.status == VMStatus.RUNNING and (0 <= self.vm.ip < len(self.instructions)):
            if executed > 0 and self.is_at_breakpoint():
                break
            if executed >= limit:
                break
            self.step_forward()
            executed += 1

        return self.history

    def get_all_snapshots(self) -> List[Dict[str, Any]]:
        """Return all generated snapshots as dicts."""
        return [s.to_dict() for s in self.history]

    @property
    def current_snapshot(self) -> VMDebugSnapshot:
        """Return the current step snapshot."""
        return self.history[self._current_step_index]
