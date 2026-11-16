from __future__ import annotations

from typing import Protocol, runtime_checkable


@runtime_checkable
class HasName(Protocol):
    """Something with a name: a bit field, an EA field, an operand."""

    name: str
