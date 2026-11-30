from __future__ import annotations

from abc import ABC, abstractmethod


class WidthRule(ABC):
    """A register width the implementation chooses, named so a group can state it as its width."""

    def __init__(self, name: str) -> None:
        self.name = name

    @abstractmethod
    def bits(self, value: int) -> int:
        """The width for the implementation value the rule reads."""

    @property
    @abstractmethod
    def values(self) -> tuple[int, ...]:
        """Every implementation value the rule reads."""

    @property
    @abstractmethod
    def symbol(self) -> tuple[str, str]:
        """The symbol a document writes sizes in, and what it stands for (B, MAX_VLEN in bytes)."""

    @abstractmethod
    def symbol_value(self, value: int) -> int:
        """The value of the symbol for an implementation value."""

    @abstractmethod
    def sail_bits(self) -> str:
        """The Sail expression of the width in bits that the rule gives when the instruction executes."""

    @abstractmethod
    def sail_value(self) -> str:
        """The Sail expression of the implementation value that the rule reads, when the model runs."""
