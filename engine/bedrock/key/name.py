from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from bedrock.key import Key
from bedrock.key.scope import KeyScope


@dataclass(frozen=True)
class Name[S: KeyScope](Key[S]):
    """A name. A member with other spellings (aliases) declares each through names()."""

    value: str
    noun = "names"

    def conflicts(self, other: Name[Any]) -> bool:
        return self.value == other.value

    @classmethod
    def of(cls, member: Any, label: str | None, position: int, owner: Any, width: int | None) -> list[Key[Any]]:
        names = member.names() if hasattr(member, "names") else (getattr(member, "identity", member.name),)
        return [cls(name) for name in names]

    def __str__(self) -> str:
        return self.value
