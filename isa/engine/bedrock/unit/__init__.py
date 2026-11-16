from __future__ import annotations

from typing import Any

from pydantic import PrivateAttr

from bedrock.entity import Entity
from bedrock.loader.kind import Kind
from bedrock.ref import Ref
from bedrock.unit.extension_bit import ExtensionBit


class Unit(Entity):
    """The base ISA or one extension. Each kind it has puts its content under that kind."""

    description: str | None = None
    depends: list[Ref[Unit]] = []
    cpuid: ExtensionBit | None = None

    _root: str = PrivateAttr(default="")
    _contents: dict[Kind[Any, Any], Any] = PrivateAttr(default_factory=dict)

    @property
    def root(self) -> str:
        """The directory of this unit's files (isa for the base)."""
        return self._root

    @property
    def number(self) -> int | None:
        """The extension's discovery leaf; the base has none."""
        return self.cpuid.leaf if self.cpuid is not None else None

    def content[C](self, kind: Kind[Unit, C]) -> C | None:
        return self._contents.get(kind)

    def contents(self) -> list[tuple[Kind[Unit, Any], Any]]:
        return list(self._contents.items())
