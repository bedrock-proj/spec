from __future__ import annotations

from typing import TYPE_CHECKING, Any

from pydantic import PrivateAttr

from bedrock.entity import Entity
from bedrock.loader.kind import Kind
from bedrock.ref import Ref

if TYPE_CHECKING:
    # The CPUID modules reach the unit's scopes, so the ISA loader rebuilds Unit once CpuidField exists.
    from bedrock.cpuid.field import CpuidField


class Unit(Entity):
    """The base ISA or one extension. Each kind it has puts its content under that kind."""

    description: str | None = None
    depends: list[Ref[Unit]] = []
    # The extension's availability bit in the CPUID extension directory (manual 16.6); the base has none.
    availability: Ref[CpuidField] | None = None

    _root: str = PrivateAttr(default="")
    _contents: dict[Kind[Any, Any], Any] = PrivateAttr(default_factory=dict)

    @property
    def root(self) -> str:
        """The directory of this unit's files (isa for the base)."""
        return self._root

    def content[C](self, kind: Kind[Unit, C]) -> C | None:
        return self._contents.get(kind)

    def contents(self) -> list[tuple[Kind[Unit, Any], Any]]:
        return list(self._contents.items())
