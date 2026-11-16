from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, ClassVar, Self

from bedrock.key.scope import KeyScope


class Key[S: KeyScope](ABC):
    """A key a member declares. S is the scope in which two keys must not conflict.

    of() reads the keys a member declares; label is the member's map key and position its place in the collection.
    """

    noun: ClassVar[str]

    @abstractmethod
    def conflicts(self, other: Self) -> bool: ...

    @classmethod
    def of(cls, member: Any, label: str | None, position: int, owner: Any, width: int | None) -> list[Key[Any]]:
        raise TypeError(f"{cls.__name__} is not a collection key")
