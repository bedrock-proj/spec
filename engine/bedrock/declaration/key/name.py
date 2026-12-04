"""String name key for identifier-keyed collections."""

from __future__ import annotations

from dataclasses import dataclass

from bedrock.declaration.key import Key


@dataclass(frozen=True)
class Name(Key[str]):
    """Unique identifier name key."""

    value: str

    def overlaps(self, other: Name) -> bool:
        return self.value == other.value

    def describe(self) -> str:
        return repr(self.value)
