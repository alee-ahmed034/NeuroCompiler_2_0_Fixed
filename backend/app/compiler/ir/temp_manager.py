"""Temporary Variable and Label Management for NeuroLang IR Generation."""

from typing import Set, Optional


class TempManager:
    """Manages unique temporary variables and branch labels during IR generation."""

    def __init__(self, user_symbols: Optional[Set[str]] = None):
        self.user_symbols: Set[str] = user_symbols or set()
        self._temp_counter: int = 0
        self._label_counter: int = 0
        self.allocated_temps: Set[str] = set()
        self.allocated_labels: Set[str] = set()

    def reset(self) -> None:
        """Reset temporary variable and label counters for deterministic compilation runs."""
        self._temp_counter = 0
        self._label_counter = 0
        self.allocated_temps.clear()
        self.allocated_labels.clear()

    def new_temp(self) -> str:
        """Allocate a new unique temporary variable name.

        Ensures collision avoidance with any declared user identifiers.
        """
        while True:
            self._temp_counter += 1
            temp_name = f"t{self._temp_counter}"
            if temp_name not in self.user_symbols and temp_name not in self.allocated_temps:
                self.allocated_temps.add(temp_name)
                return temp_name

    def new_label(self, prefix: str = "L") -> str:
        """Allocate a new unique control-flow label name."""
        self._label_counter += 1
        label_name = f"{prefix}_{self._label_counter}" if prefix != "L" else f"L{self._label_counter}"
        self.allocated_labels.add(label_name)
        return label_name

    @property
    def total_temps_count(self) -> int:
        """Total number of unique temporary variables allocated."""
        return len(self.allocated_temps)

    @property
    def total_labels_count(self) -> int:
        """Total number of unique labels allocated."""
        return len(self.allocated_labels)
