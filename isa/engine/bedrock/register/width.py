"""Abstract register width rule resolved at load time by extension modules (D5)."""

from __future__ import annotations

from abc import ABC, abstractmethod

from bedrock.declaration.specification import Spec


class WidthRule(ABC):
    """Named implementation-defined register width rule declared on a `RegisterGroup`."""

    def __init__(self, name: str) -> None:
        self.name = name

    @abstractmethod
    def bits(self, value: int) -> int:
        """Return register width in bits for the given implementation value."""

    @abstractmethod
    def values(self, spec: Spec) -> tuple[int, ...]:
        """Return valid implementation parameter values derived from declarations in `spec`."""

    @abstractmethod
    def symbol_value(self, value: int) -> int:
        """Return the document symbol's numeric value corresponding to `value`."""

    @property
    def symbol(self) -> tuple[str, str]:
        """Return `(short_symbol, denominator_label)` pair for state-record sizing equations."""
        return (self.name[:1], self.name)
