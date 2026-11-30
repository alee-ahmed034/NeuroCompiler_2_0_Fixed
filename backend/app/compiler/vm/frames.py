"""NeuroVM Call Frame Implementation for Subroutine Activation Records."""

from typing import List, Dict, Any, Optional


class CallFrame:
    """Activation record representing a function invocation frame on the call stack."""

    def __init__(
        self,
        func_name: str,
        return_ip: Optional[int] = None,
        args: Optional[List[Any]] = None,
        is_main: bool = False,
    ):
        self.func_name: str = func_name
        self.return_ip: Optional[int] = return_ip
        self.variables: Dict[str, Any] = {}
        self.declared_types: Dict[str, str] = {}
        self.args: List[Any] = list(args) if args is not None else []
        self.params_bound: int = 0
        self.pending_args: List[Any] = []
        self.is_main: bool = is_main

    def snapshot(self) -> Dict[str, Any]:
        """Produce a clean serialized view of the local variable environment."""
        clean_vars: Dict[str, Any] = {}
        for k, v in self.variables.items():
            if v is UNINITIALIZED:
                clean_vars[k] = "<uninitialized>"
            elif isinstance(v, (int, float, bool, str)):
                clean_vars[k] = v
            else:
                clean_vars[k] = str(v)
        return {
            "function": self.func_name,
            "return_ip": self.return_ip,
            "variables": clean_vars,
            "pending_args": list(self.pending_args),
        }

    def __repr__(self) -> str:
        return f"CallFrame({self.func_name}, vars={len(self.variables)}, ret={self.return_ip})"


# Sentinel object for declared but unassigned variables
class _UninitializedSentinel:
    def __repr__(self) -> str:
        return "<UNINITIALIZED>"

    def __str__(self) -> str:
        return "<UNINITIALIZED>"


UNINITIALIZED = _UninitializedSentinel()
