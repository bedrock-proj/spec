"""Subtarget features: one for each CPUID predicate field that an instruction form requires."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from graphlib import TopologicalSorter

from bedrock.cpuid.field.predicate import PredicateField
from bedrock.declaration.error import LoadError
from bedrock.declaration.path import Path
from bedrock.specification import Isa
from bedrock.tablegen.declaration.entity import identifier


@dataclass(frozen=True)
class Feature:
    """The subtarget feature and assembler predicate of one CPUID predicate field."""

    name: str
    predicate: str
    option: str
    identity: str
    implies: tuple[str, ...]


@dataclass(frozen=True)
class Features:
    """The features in an order where each comes after the features it implies."""

    items: tuple[Feature, ...]
    by_path: Mapping[Path, Feature]

    def of(self, field: PredicateField) -> Feature:
        return self.by_path[field.path]


def features(isa: Isa) -> Features:
    """The features of the predicate fields that the forms of `isa` require. A unit's availability field implies the
    availability fields of the units it depends on.
    """
    fields: dict[Path, PredicateField] = {}
    for instruction in isa.instructions():
        unit = isa.unit_of(instruction)
        for form in instruction.forms:
            for field in form.all_required_cpuid(unit, instruction.required_cpuid):
                fields[field.path] = field

    names: dict[Path, str] = {}
    for path in sorted(fields, key=str):
        name = identifier(fields[path].identity)
        if name in names.values():
            raise LoadError(f"{path}: two required CPUID fields are both named {fields[path].identity}")
        names[path] = name

    implied: dict[Path, tuple[Path, ...]] = {
        unit.availability.path: tuple(
            dependency.target.availability.path
            for dependency in unit.depends
            if dependency.target.availability is not None and dependency.target.availability.path in names
        )
        for unit in isa.units.elements
        if unit.availability is not None and unit.availability.path in names
    }
    order = TopologicalSorter({path: implied.get(path, ()) for path in names}).static_order()
    by_path = {
        path: Feature(
            name=names[path],
            predicate="Has" + names[path],
            option=names[path].lower().replace("_", "-"),
            identity=fields[path].identity,
            implies=tuple(names[other] for other in implied.get(path, ())),
        )
        for path in order
    }
    return Features(items=tuple(by_path.values()), by_path=by_path)
