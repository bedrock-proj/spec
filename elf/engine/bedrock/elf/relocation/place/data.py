"""A data word in a section: a relocation place whose field has the relocation's own width (U-149)."""

from __future__ import annotations

from collections.abc import Iterator
from typing import Literal

from bedrock.elf.relocation.place import FieldSite, Place, Width
from bedrock.specification import Isa


class DataPlace(Place):
    """A data word in a section. A data word is as wide as the field of the relocation that writes it."""

    data: Literal[True] = True

    def fields(self, isa: Isa, width: Width) -> Iterator[FieldSite]:
        yield FieldSite(None, width)

    def describe(self) -> str:
        return "a data word"
