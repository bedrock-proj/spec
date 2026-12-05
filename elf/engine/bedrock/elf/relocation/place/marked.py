"""The place of the relocation that a marker relocation marks: a relocation place without a field (U-149)."""

from __future__ import annotations

from collections.abc import Iterator
from typing import Literal

from bedrock.elf.relocation.place import FieldSite, Place, Width
from bedrock.specification import Isa


class RelocationPlace(Place):
    """The place of the relocation that a marker relocation marks: the entry just before the marker in its relocation
    section. The marker has no field.
    """

    relocation: Literal[True] = True

    def fields(self, isa: Isa, width: Width) -> Iterator[FieldSite]:
        yield FieldSite(None, 0)

    def describe(self) -> str:
        return "the place of the relocation that it marks"
