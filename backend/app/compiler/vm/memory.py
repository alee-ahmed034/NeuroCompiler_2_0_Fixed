"""NeuroVM Memory Manager for Global and Frame-Local Variable Storage."""

from typing import Dict, List, Any, Optional, Tuple
from app.compiler.vm.frames import CallFrame, UNINITIALIZED
from app.compiler.vm.errors import VMDiagnostic, VMErrorCode, VMRuntimeError


class MemoryManager:
    """Manages global memory and activation call frames with lexical scoping."""

    def __init__(self, max_call_depth: int = 1000):
        self.global_memory: Dict[str, Any] = {}
        self.global_types: Dict[str, str] = {}
        self.call_stack: List[CallFrame] = []
        self.max_call_depth: int = max_call_depth
        self.top_level_pending_args: List[Any] = []
        self.frames_created_count: int = 0

    def current_frame(self) -> Optional[CallFrame]:
        """Return the active call frame at the top of the call stack, or None if at top-level."""
        return self.call_stack[-1] if self.call_stack else None

    def enter_frame(
        self,
        func_name: str,
        return_ip: Optional[int] = None,
        args: Optional[List[Any]] = None,
        is_main: bool = False,
        instruction_index: Optional[int] = None,
        line: Optional[int] = None,
        column: Optional[int] = None,
    ) -> CallFrame:
        """Push a new function activation record onto the call stack."""
        if len(self.call_stack) >= self.max_call_depth:
            raise VMRuntimeError(
                VMDiagnostic(
                    code=VMErrorCode.CALL_STACK_OVERFLOW.value,
                    message=f"Maximum call stack depth of {self.max_call_depth} exceeded (possible infinite recursion)",
                    instruction_index=instruction_index,
                    line=line,
                    column=column,
                    context=f"call_depth:{len(self.call_stack)}",
                )
            )
        frame = CallFrame(func_name=func_name, return_ip=return_ip, args=args, is_main=is_main)
        self.call_stack.append(frame)
        self.frames_created_count += 1
        return frame

    def exit_frame(self) -> Optional[CallFrame]:
        """Pop the current activation record from the call stack."""
        if not self.call_stack:
            return None
        return self.call_stack.pop()

    def declare_variable(
        self,
        name: str,
        var_type: Optional[str] = None,
        is_global: bool = False,
    ) -> None:
        """Declare a variable in the local frame or global storage."""
        frame = self.current_frame()
        if frame is not None and not is_global:
            # If function has unbound arguments, bind parameter to argument
            if frame.params_bound < len(frame.args):
                frame.variables[name] = frame.args[frame.params_bound]
                frame.params_bound += 1
            else:
                frame.variables[name] = UNINITIALIZED
            if var_type:
                frame.declared_types[name] = var_type
        else:
            self.global_memory[name] = UNINITIALIZED
            if var_type:
                self.global_types[name] = var_type

    def set_variable(self, name: str, value: Any) -> None:
        """Store a value into a variable, updating local frame first or global storage."""
        frame = self.current_frame()
        if frame is not None:
            # Check if variable exists locally
            if name in frame.variables:
                frame.variables[name] = value
                return
            # Check if variable exists globally
            if name in self.global_memory:
                self.global_memory[name] = value
                return
            # Otherwise, new local temporary or local variable
            frame.variables[name] = value
        else:
            self.global_memory[name] = value

    def get_variable(
        self,
        name: str,
        instruction_index: Optional[int] = None,
        line: Optional[int] = None,
        column: Optional[int] = None,
    ) -> Any:
        """Retrieve the value of a variable. Raises VMRuntimeError if undefined or uninitialized."""
        frame = self.current_frame()
        if frame is not None and name in frame.variables:
            val = frame.variables[name]
            if val is UNINITIALIZED:
                raise VMRuntimeError(
                    VMDiagnostic(
                        code=VMErrorCode.UNDEFINED_VARIABLE.value,
                        message=f"Variable '{name}' is uninitialized before use in function '{frame.func_name}'",
                        instruction_index=instruction_index,
                        line=line,
                        column=column,
                        context=f"var:{name}",
                    )
                )
            return val

        if name in self.global_memory:
            val = self.global_memory[name]
            if val is UNINITIALIZED:
                raise VMRuntimeError(
                    VMDiagnostic(
                        code=VMErrorCode.UNDEFINED_VARIABLE.value,
                        message=f"Global variable '{name}' is uninitialized before use",
                        instruction_index=instruction_index,
                        line=line,
                        column=column,
                        context=f"var:{name}",
                    )
                )
            return val

        # Variable is undefined in both local frame and global memory
        scope_desc = f"in function '{frame.func_name}'" if frame else "in global scope"
        raise VMRuntimeError(
            VMDiagnostic(
                code=VMErrorCode.UNDEFINED_VARIABLE.value,
                message=f"Undefined variable or temporary '{name}' accessed {scope_desc}",
                instruction_index=instruction_index,
                line=line,
                column=column,
                context=f"var:{name}",
            )
        )

    def get_pending_args(self) -> List[Any]:
        """Return the current active list of pending function arguments."""
        frame = self.current_frame()
        return frame.pending_args if frame else self.top_level_pending_args

    def snapshot(self) -> Dict[str, Any]:
        """Create a full snapshot of global memory and current local memory for reporting."""
        clean_globals: Dict[str, Any] = {}
        for k, v in self.global_memory.items():
            if v is UNINITIALIZED:
                clean_globals[k] = "<uninitialized>"
            elif isinstance(v, (int, float, bool, str)):
                clean_globals[k] = v
            else:
                clean_globals[k] = str(v)

        frame = self.current_frame()
        clean_locals: Dict[str, Any] = {}
        if frame:
            for k, v in frame.variables.items():
                if v is UNINITIALIZED:
                    clean_locals[k] = "<uninitialized>"
                elif isinstance(v, (int, float, bool, str)):
                    clean_locals[k] = v
                else:
                    clean_locals[k] = str(v)

        return {
            "globals": clean_globals,
            "locals": clean_locals,
            "call_depth": len(self.call_stack),
        }
