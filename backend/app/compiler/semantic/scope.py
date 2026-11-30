"""Lexical scope hierarchy and Symbol Table management for NeuroLang."""

from typing import Dict, List, Optional, Any
from app.compiler.semantic.symbol import Symbol


class Scope:
    """Represents an individual lexical scope in the scope tree."""

    def __init__(self, scope_id: int, name: str, parent: Optional["Scope"] = None):
        self.scope_id = scope_id
        self.name = name
        self.parent = parent
        self.children: List["Scope"] = []
        self.symbols: Dict[str, Symbol] = {}

    def define(self, symbol: Symbol) -> bool:
        """Define a symbol in the current scope.

        Returns:
            True if defined successfully, False if a symbol with the same name
            already exists in THIS scope (duplicate declaration).
        """
        if symbol.name in self.symbols:
            return False
        self.symbols[symbol.name] = symbol
        return True

    def lookup_current(self, name: str) -> Optional[Symbol]:
        """Search for a symbol strictly within this scope."""
        return self.symbols.get(name)

    def lookup(self, name: str) -> Optional[Symbol]:
        """Search for a symbol in this scope, walking up ancestor scopes if necessary."""
        if name in self.symbols:
            return self.symbols[name]
        if self.parent is not None:
            return self.parent.lookup(name)
        return None

    def to_dict(self) -> Dict[str, Any]:
        """Convert scope representation to dictionary for API serialization."""
        return {
            "scope_id": self.scope_id,
            "name": self.name,
            "parent_id": self.parent.scope_id if self.parent else None,
            "symbols": list(self.symbols.keys()),
        }

    def __repr__(self) -> str:
        parent_name = f", parent='{self.parent.name}'" if self.parent else ""
        return f"<Scope id={self.scope_id} name='{self.name}' symbols={list(self.symbols.keys())}{parent_name}>"


class SymbolTable:
    """Manages the full tree of lexical scopes and symbol lookups across a compilation unit."""

    def __init__(self):
        self._scope_counter: int = 0
        self.root: Scope = Scope(scope_id=0, name="global", parent=None)
        self.current_scope: Scope = self.root
        self.all_scopes: List[Scope] = [self.root]

    def enter_scope(self, name: str) -> Scope:
        """Create and enter a new child scope under the current active scope."""
        self._scope_counter += 1
        new_scope = Scope(
            scope_id=self._scope_counter,
            name=name,
            parent=self.current_scope,
        )
        self.current_scope.children.append(new_scope)
        self.current_scope = new_scope
        self.all_scopes.append(new_scope)
        return new_scope

    def exit_scope(self) -> Optional[Scope]:
        """Exit the current active scope and restore its parent as active."""
        if self.current_scope.parent is not None:
            self.current_scope = self.current_scope.parent
        return self.current_scope

    def define(self, symbol: Symbol) -> bool:
        """Define a symbol in the current active scope."""
        return self.current_scope.define(symbol)

    def lookup(self, name: str) -> Optional[Symbol]:
        """Look up a symbol starting from the current active scope up to global."""
        return self.current_scope.lookup(name)

    def lookup_current(self, name: str) -> Optional[Symbol]:
        """Look up a symbol strictly in the current active scope."""
        return self.current_scope.lookup_current(name)

    def get_all_symbols(self) -> List[Symbol]:
        """Collect all symbols defined across all scopes."""
        result: List[Symbol] = []
        for scope in self.all_scopes:
            result.extend(scope.symbols.values())
        return result

    def get_total_symbols_count(self) -> int:
        """Total number of symbols defined across all scopes."""
        return sum(len(s.symbols) for s in self.all_scopes)

    def get_total_scopes_count(self) -> int:
        """Total number of scopes created."""
        return len(self.all_scopes)

    def to_dict(self) -> Dict[str, Any]:
        """Serialize entire symbol table hierarchy for API delivery."""
        return {
            "scopes": [s.to_dict() for s in self.all_scopes],
            "symbols": [sym.to_dict() for sym in self.get_all_symbols()],
        }
