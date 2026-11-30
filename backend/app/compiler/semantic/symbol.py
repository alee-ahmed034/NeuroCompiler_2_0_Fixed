"""Symbol representation for the NeuroLang Symbol Table."""

from dataclasses import dataclass
from enum import Enum
from typing import Optional, List, Dict, Any


class SymbolKind(str, Enum):
    """Classification of symbols in NeuroLang programs."""
    VARIABLE = "variable"
    FUNCTION = "function"
    PARAMETER = "parameter"


@dataclass
class Symbol:
    """Represents an identifier declared in a NeuroLang program with its metadata."""
    name: str
    symbol_type: str
    kind: SymbolKind
    line: int
    column: int
    start_offset: int
    end_offset: int
    scope_id: int
    scope_name: str
    parameters: Optional[List[Dict[str, Any]]] = None
    return_type: Optional[str] = None
    is_initialized: bool = False

    def to_dict(self) -> Dict[str, Any]:
        """Convert symbol metadata to a JSON-serializable dictionary."""
        data: Dict[str, Any] = {
            "name": self.name,
            "symbol_type": self.symbol_type,
            "kind": self.kind.value,
            "line": self.line,
            "column": self.column,
            "start_offset": self.start_offset,
            "end_offset": self.end_offset,
            "scope_id": self.scope_id,
            "scope_name": self.scope_name,
            "is_initialized": self.is_initialized,
        }
        if self.kind == SymbolKind.FUNCTION:
            data["return_type"] = self.return_type
            data["parameters"] = self.parameters or []
        return data

    def __repr__(self) -> str:
        if self.kind == SymbolKind.FUNCTION:
            params_str = ", ".join(f"{p.get('type')} {p.get('name')}" for p in (self.parameters or []))
            return f"<Symbol(Function): {self.return_type} {self.name}({params_str}) in {self.scope_name}:{self.scope_id}>"
        return f"<Symbol({self.kind.value}): {self.symbol_type} {self.name} in {self.scope_name}:{self.scope_id}>"
