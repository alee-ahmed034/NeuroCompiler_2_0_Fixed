"""NeuroVM Operand Stack Implementation."""

from typing import List, Any
from app.compiler.vm.errors import VMDiagnostic, VMErrorCode, VMRuntimeError


class OperandStack:
    """Evaluation operand stack maintaining LIFO semantics for stack-machine operations."""

    def __init__(self, max_capacity: int = 10000):
        self._items: List[Any] = []
        self.max_capacity: int = max_capacity
        self.max_depth_seen: int = 0

    def push(self, value: Any) -> None:
        """Push a value onto the evaluation stack."""
        if len(self._items) >= self.max_capacity:
            raise VMRuntimeError(
                VMDiagnostic(
                    code=VMErrorCode.CALL_STACK_OVERFLOW.value,
                    message=f"Operand stack overflow: capacity limit of {self.max_capacity} exceeded",
                    context=f"capacity:{self.max_capacity}",
                )
            )
        self._items.append(value)
        if len(self._items) > self.max_depth_seen:
            self.max_depth_seen = len(self._items)

    def pop(self, instruction_index: int = None, line: int = None, column: int = None) -> Any:
        """Pop and return the top item from the stack. Raises VMRuntimeError on underflow."""
        if not self._items:
            raise VMRuntimeError(
                VMDiagnostic(
                    code=VMErrorCode.STACK_UNDERFLOW.value,
                    message="Operand stack underflow: attempted to pop from an empty evaluation stack",
                    instruction_index=instruction_index,
                    line=line,
                    column=column,
                )
            )
        return self._items.pop()

    def peek(self, instruction_index: int = None, line: int = None, column: int = None) -> Any:
        """Inspect top stack item without popping. Raises VMRuntimeError on empty stack."""
        if not self._items:
            raise VMRuntimeError(
                VMDiagnostic(
                    code=VMErrorCode.STACK_UNDERFLOW.value,
                    message="Operand stack underflow: attempted to peek from an empty evaluation stack",
                    instruction_index=instruction_index,
                    line=line,
                    column=column,
                )
            )
        return self._items[-1]

    def is_empty(self) -> bool:
        """Check if operand stack is currently empty."""
        return len(self._items) == 0

    def clear(self) -> None:
        """Empty the operand stack."""
        self._items.clear()

    def size(self) -> int:
        """Return the current number of elements on the stack."""
        return len(self._items)

    def snapshot(self) -> List[Any]:
        """Return a copy of the stack elements formatted for tracing/inspection."""
        formatted: List[Any] = []
        for item in self._items:
            if isinstance(item, bool):
                formatted.append(item)
            elif isinstance(item, (int, float, str)):
                formatted.append(item)
            else:
                formatted.append(str(item))
        return formatted

    def __len__(self) -> int:
        return len(self._items)

    def __repr__(self) -> str:
        return f"OperandStack({self._items!r})"
