from __future__ import annotations

from abc import ABC, abstractmethod

from bedrock.loader.registry import Registry


class WidthRule(ABC):
    """A register width the implementation chooses, named so a group can state it as its width."""

    def __init__(self, name: str) -> None:
        self.name = name

    @abstractmethod
    def bits(self, value: int) -> int:
        """The width for the implementation value the rule reads."""

    @abstractmethod
    def values(self, registry: Registry) -> tuple[int, ...]:
        """Every implementation value the rule reads, from the declarations in registry."""

    @property
    @abstractmethod
    def symbol(self) -> tuple[str, str]:
        """The symbol a document writes sizes in, and what it stands for (B, MAX_VLEN in bytes)."""

    @abstractmethod
    def symbol_value(self, value: int) -> int:
        """The value of the symbol for an implementation value."""
