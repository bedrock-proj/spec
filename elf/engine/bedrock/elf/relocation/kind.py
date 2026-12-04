"""The relocation collection: elf/relocations/relocation.yaml lists one member directory per relocation."""

from __future__ import annotations

from collections.abc import Hashable, Iterable
from typing import Any

from bedrock.collection import Collection
from bedrock.collection.layout.directory import DirectoryLayout
from bedrock.elf.relocation import Relocation
from bedrock.elf.relocation.place import (
    SYMBOL_SIZE,
    ULEB128,
    DataPlace,
    FormPlace,
    InstructionPlace,
    OperandPlace,
    Place,
    RelocationPlace,
    Width,
)
from bedrock.errors import LoadError
from bedrock.key.keys import Keys
from bedrock.key.name import Name
from bedrock.key.number import Number
from bedrock.key.scope import CollectionScope
from bedrock.loader.context import LoadContext
from bedrock.loader.kind import CollectionKind
from bedrock.loader.registry import Registry


class RelocationKind(CollectionKind[Any, Relocation]):
    def check(self, context: LoadContext, owner: Any, relocations: Collection[Any, Relocation]) -> None:
        for relocation in relocations:
            for place in relocation.places:
                _check_place(context.registry, relocation, place)
        default_relocations(context.registry, relocations)


def _check_place(registry: Registry, relocation: Relocation, place: Place) -> None:
    """The place has a field of the relocation's width; each instruction an operand place names has one."""
    found = list(place.widths(registry))
    fitting = {site for site, width in found if width == relocation.bits}
    missing = {site for site, _ in found} - fitting
    if not fitting or (isinstance(place, OperandPlace) and place.instructions and missing):
        where = ", ".join(sorted(missing)) if fitting else _name(place)
        raise LoadError(f"{relocation.path}: {where} has no {_width(relocation.bits)} field")


def _width(width: Width) -> str:
    if width == ULEB128:
        return "ULEB128"
    if width == SYMBOL_SIZE:
        return "symbol-size"
    return f"{width}-bit"


def default_relocations(
    registry: Registry, relocations: Iterable[Relocation]
) -> dict[tuple[Hashable, Width], Relocation]:
    """The relocation an assembler writes for a symbol in a field without an annotation, by the field's site and
    width: the one with a notation whose calculation is plain (Relocation.calculation.plain). A calculation that
    subtracts place is the default only in an instruction field, which the instruction adds to its own address; a data
    word takes it through its annotation. Two for one field are a load error. Needs resolved references.
    """
    defaults: dict[tuple[Hashable, Width], Relocation] = {}
    for relocation in relocations:
        if relocation.notation is None or not relocation.calculation.plain():
            continue
        relative = relocation.calculation.subtracts_place()
        for place in relocation.places:
            if relative and isinstance(place, DataPlace):
                continue
            for site, bits in place.widths(registry):
                if bits != relocation.bits:
                    continue
                other = defaults.setdefault((site, bits), relocation)
                if other is not relocation:
                    raise LoadError(
                        f"{relocation.path}: {other.path} is also the relocation of a {bits}-bit field of {site} that "
                        "has no annotation"
                    )
    return defaults


def _name(place: Place) -> str:
    if isinstance(place, DataPlace):
        return "a data word"
    if isinstance(place, OperandPlace):
        return f"an operand of kind {place.operand.kind_name()}"
    if isinstance(place, RelocationPlace):
        return "the place of another relocation"
    if isinstance(place, FormPlace):
        return place.form.get().path
    if isinstance(place, InstructionPlace):
        return place.instruction.get().path
    raise TypeError(place)


RELOCATIONS = RelocationKind(
    "relocations",
    DirectoryLayout("relocations", "relocation", "relocation"),
    Collection[Keys[Name[CollectionScope], Number[int, CollectionScope]], Relocation],
)
