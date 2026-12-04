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
    found = list(place.fields(registry))
    fitting = {field.owner for field in found if field.bits == relocation.bits}
    missing = {field.owner for field in found} - fitting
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
) -> dict[tuple[Hashable, Width, bool], Relocation]:
    """The relocation an assembler writes for a symbol in a field without an annotation, by the field's owner, width
    and whether the instruction adds it to its own address (Relocations chapter): the one with a notation and a plain
    calculation (Relocation.calculation.plain) that subtracts place exactly when the instruction adds the field to its
    own address. A data word adds nothing. Two for one field are a load error. Needs resolved references.
    """
    defaults: dict[tuple[Hashable, Width, bool], Relocation] = {}
    for relocation in relocations:
        if relocation.notation is None or not relocation.calculation.plain():
            continue
        relative = relocation.calculation.subtracts_place()
        for place in relocation.places:
            for field in place.fields(registry):
                if field.bits != relocation.bits or field.relative != relative:
                    continue
                other = defaults.setdefault((field.owner, field.bits, field.relative), relocation)
                if other is not relocation:
                    raise LoadError(
                        f"{relocation.path}: {other.path} is also the relocation of a {field.bits}-bit field of "
                        f"{field.owner} that has no annotation"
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
