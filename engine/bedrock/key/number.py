from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from bedrock.errors import LoadError
from bedrock.key import Key
from bedrock.key.scope import KeyScope
from bedrock.value_set import ValueRange


@dataclass(frozen=True)
class Number[W: int, S: KeyScope](Key[S]):
    """A W-bit number or the range low..high. W is Literal[n], or int for a number of any width.

    A member declares it through its number property; None declares no number.
    """

    low: int
    high: int
    noun = "numbers"

    @classmethod
    def of_value(cls, value: int | ValueRange) -> Number[Any, Any]:
        return cls(value, value) if isinstance(value, int) else cls(value.start, value.end)

    def conflicts(self, other: Number[Any, Any]) -> bool:
        return self.low <= other.high and other.low <= self.high

    @classmethod
    def of(cls, member: Any, label: str | None, position: int, owner: Any, width: int | None) -> list[Key[Any]]:
        value = member.number
        if value is None:
            return []
        key = cls.of_value(value)
        if key.low < 0 or (width is not None and key.high >= 1 << width):
            raise LoadError(f"{member.path}: {key} is not a {width}-bit number")
        return [key]

    def __str__(self) -> str:
        return f"{self.low:#x}" if self.low == self.high else f"{self.low:#x}..{self.high:#x}"
