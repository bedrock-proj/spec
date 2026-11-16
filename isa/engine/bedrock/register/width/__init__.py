from __future__ import annotations

from abc import ABC, abstractmethod


class WidthRule(ABC):
    """A register width the implementation chooses, named so a group can state it as its width."""

    def __init__(self, name: str) -> None:
        self.name = name

    @abstractmethod
    def bits(self, value: int) -> int:
        """The width for the implementation value the rule reads."""
