from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from bedrock.key import Key
from bedrock.key.scope import KeyScope


class NamesMixin:
    """A member that goes by names in its collection: its own, and other spellings (aliases) if it has any."""

    def names(self) -> tuple[str, ...]:
        raise NotImplementedError


@dataclass(frozen=True)
class Name[S: KeyScope](Key[S]):
    """A name. A member that goes by several names declares each through names(); any other member has a name."""

    value: str
    noun = "names"

    def conflicts(self, other: Name[Any]) -> bool:
        return self.value == other.value

    @classmethod
    def of(cls, member: Any, label: str | None, position: int, owner: Any, width: int | None) -> list[Key[Any]]:
        names = member.names() if isinstance(member, NamesMixin) else (member.name,)
        return [cls(name) for name in names]

    def __str__(self) -> str:
        return self.value
