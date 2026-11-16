from __future__ import annotations

from dataclasses import dataclass

from bedrock.key import Key


@dataclass(frozen=True)
class Name(Key):
    value: str

    def conflicts(self, other: Name) -> bool:
        return self.value == other.value

    def __str__(self) -> str:
        return self.value
