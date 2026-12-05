"""Relocations (U-147, U-149): one element of elf/relocations/ per ELF relocation type, the check of its name and of the
places that it names, and the relocation that an assembler writes for a field without an annotation.
"""

from __future__ import annotations

from collections.abc import Iterable
from enum import StrEnum
from typing import Annotated, Any, Self

from pydantic import BeforeValidator, Field, model_validator

from bedrock.declaration.entity import Entity
from bedrock.declaration.error import LoadError
from bedrock.declaration.key import Number
from bedrock.declaration.kind import Kind
from bedrock.declaration.path import Path
from bedrock.declaration.tex_text import TexText
from bedrock.elf.relocation.calculation import CalculationText
from bedrock.elf.relocation.naming import RelocationNaming
from bedrock.elf.relocation.place import SYMBOL_SIZE, Width
from bedrock.elf.relocation.place.data import DataPlace
from bedrock.elf.relocation.place.form import FormPlace
from bedrock.elf.relocation.place.instruction import InstructionPlace
from bedrock.elf.relocation.place.marked import RelocationPlace
from bedrock.elf.relocation.place.operand import OperandPlace
from bedrock.specification import Isa


def _flag(value: Any) -> Any:
    """A declaration writes a data word and the place of a marked relocation as a bare word."""
    return {value: True} if value in ("data", "relocation") else value


AnyPlace = Annotated[DataPlace | OperandPlace | FormPlace | InstructionPlace | RelocationPlace, BeforeValidator(_flag)]


class Overflow(StrEnum):
    """check: a result outside the field's range is a link error. wrap: the field keeps the low bits."""

    CHECK = "check"
    WRAP = "wrap"


class Relocation(Entity):
    """An ELF relocation type. bits is the width of its field (0 for none). notation is the name an assembler source
    writes after @; a relocation that only linkers and loaders write has none.
    """

    number: int = Field(ge=0)
    description: TexText = Field(min_length=1)
    calculation: CalculationText
    bits: Width
    signed: bool = False
    overflow: Overflow | None = None
    notation: str | None = None
    places: tuple[AnyPlace, ...] = ()

    @model_validator(mode="after")
    def _field(self) -> Self:
        if self.bits in (0, SYMBOL_SIZE) and self.overflow is not None:
            raise ValueError("a relocation without a field of a number of bits has no overflow rule")
        if self.signed and self.overflow is None:
            raise ValueError("a signed field has an overflow rule")
        return self

    @property
    def is_architectural_name(self) -> bool:
        return True


RELOCATIONS: Kind[Relocation] = Kind(
    model=Relocation, plural="relocations", noun="relocation", key_of=lambda relocation: Number(relocation.number)
)


def check_relocations(relocations: Iterable[Relocation], isa: Isa, naming: RelocationNaming) -> None:
    """Each name starts with the prefix of the naming and each notation is the rest of the name in lowercase; each place
    has a field of the relocation's width, and so does each instruction that an operand place names; no two relocations
    are the default of one field. Needs resolved references.
    """
    found = tuple(relocations)
    for relocation in found:
        if not relocation.name.startswith(naming.prefix):
            raise LoadError(f"a relocation name starts with {naming.prefix}", path=str(relocation.path))
        own = naming.notation(relocation.name)
        if relocation.notation is not None and relocation.notation != own:
            raise LoadError(f"the notation of {relocation.name} is {own}", path=str(relocation.path))
        for place in relocation.places:
            fields = list(place.fields(isa, relocation.bits))
            fitting = {field.owner for field in fields if field.bits == relocation.bits}
            missing = {field.owner for field in fields} - fitting
            if not fitting or (isinstance(place, OperandPlace) and place.instructions and missing):
                where = ", ".join(sorted(str(owner) for owner in missing)) if fitting else place.describe()
                width = f"{relocation.bits}-bit" if isinstance(relocation.bits, int) else relocation.bits
                raise LoadError(f"{where} has no {width} field", path=str(relocation.path))
    default_relocations(found, isa)


def default_relocations(
    relocations: Iterable[Relocation], isa: Isa
) -> dict[tuple[Path | None, Width, bool], Relocation]:
    """The relocation that an assembler writes for a symbol in a field without an annotation, by the field's owner
    (none for a data word), width and whether the instruction adds the field to its own address (Relocations chapter):
    the one with a notation and a plain calculation that subtracts place exactly when the instruction adds the field to
    its own address. Two for one field are a load error. Needs resolved references.
    """
    defaults: dict[tuple[Path | None, Width, bool], Relocation] = {}
    for relocation in relocations:
        if relocation.notation is None or not relocation.calculation.plain():
            continue
        relative = relocation.calculation.subtracts_place()
        for place in relocation.places:
            for field in place.fields(isa, relocation.bits):
                if field.bits != relocation.bits or field.relative != relative:
                    continue
                other = defaults.setdefault((field.owner, field.bits, field.relative), relocation)
                if other is not relocation:
                    owner = "a data word" if field.owner is None else str(field.owner)
                    raise LoadError(
                        f"{other.path} is also the relocation of a {field.bits}-bit field of {owner} that has no "
                        "annotation",
                        path=str(relocation.path),
                    )
    return defaults
