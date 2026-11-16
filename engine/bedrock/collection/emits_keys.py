from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from bedrock.key import Key
from bedrock.key.scope import KeyScope


@dataclass(frozen=True)
class EmittedKey:
    """A key a member declares outside its own collection. owner splits a parametrized or collection scope."""

    scope: type[KeyScope]
    owner: str | None
    key: Key[Any]
    where: str


class EmitsKeysMixin:
    """A member that declares keys outside its own collection (an opcode pattern, a generated CPUID leaf)."""

    def emitted_keys(self, context: Any, parent: Any, where: str) -> list[EmittedKey]:
        """parent holds the collection the member is in; where names the member in messages."""
        raise NotImplementedError
