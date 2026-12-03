"""Relocations (U-147, U-149): one element of elf/relocations/ per ELF relocation type."""

from __future__ import annotations

from enum import StrEnum
from typing import Self

from pydantic import Field, model_validator

from bedrock.elf.relocation.calculation import CalculationText
from bedrock.elf.relocation.place import ULEB128, AnyPlace, Width
from bedrock.entity import Entity

PREFIX = "R_BEDROCK_"
# The widths of a relocation field that holds a number whose range the relocation states.
NUMBER_WIDTHS: tuple[Width, ...] = (6, 8, 16, 32, 64, ULEB128)


class Overflow(StrEnum):
    """check: a result outside the field's range is a link error. wrap: the field keeps the low bits."""

    CHECK = "check"
    WRAP = "wrap"


class Relocation(Entity):
    """An ELF relocation type. bits is the width of its field (0 for none, uleb128 for a ULEB128 number, variable for
    the symbol's size). notation is the name an assembler source writes after @; a relocation that only linkers and
    loaders write has none.
    """

    number: int = Field(ge=0)
    description: str
    calculation: CalculationText
    bits: Width
    signed: bool = False
    overflow: Overflow | None = None
    notation: str | None = None
    places: list[AnyPlace] = []

    @model_validator(mode="after")
    def _field(self) -> Self:
        if not self.name.startswith(PREFIX):
            raise ValueError(f"a relocation name starts with {PREFIX}")
        numeric = self.bits in NUMBER_WIDTHS
        if (self.overflow is not None) != numeric:
            raise ValueError(f"a relocation has an overflow rule exactly when its field is {NUMBER_WIDTHS} wide")
        if self.signed and not numeric:
            raise ValueError("only a field that holds a number is signed")
        own = self.name.removeprefix(PREFIX).lower()
        if self.notation is not None and self.notation != own:
            raise ValueError(f"the notation of {self.name} is {own}")
        return self
