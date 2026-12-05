"""Where a relocation field is (U-149): the kinds of place, each in its own module below this one, and the fields that a
place has.
"""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass
from typing import Literal

from pydantic import BaseModel, ConfigDict

from bedrock.declaration.path import Path
from bedrock.specification import Isa

# The width of a relocation field: bits, a ULEB128 number as long as the object gives it, or the symbol's size.
SYMBOL_SIZE = "variable"
type Width = int | Literal["uleb128", "variable"]


@dataclass(frozen=True)
class FieldSite:
    """A field that a place has: the instruction or EA form that has it (none for a data word or a relocation entry),
    its width, and whether the instruction adds the value it holds to its own address.
    """

    owner: Path | None
    bits: Width
    relative: bool = False


class Place(BaseModel):
    """Where a relocation field is."""

    model_config = ConfigDict(extra="forbid")

    def fields(self, isa: Isa, width: Width) -> Iterator[FieldSite]:
        """Each field of the place, for a relocation whose field is width wide. Needs resolved references."""
        raise NotImplementedError

    def describe(self) -> str:
        """The place in a load error message."""
        raise NotImplementedError
