"""The leaves of the CPUID results: each index with result fields sits in a declared leaf of a class, or in the
discovery leaf of the extension that declares it (U-092). An index takes the name of its leaf and its own.
"""

from __future__ import annotations

from dataclasses import dataclass

from bedrock.cpuid.classes import CpuidClass
from bedrock.cpuid.index import CpuidIndex
from bedrock.declaration.path import Path
from bedrock.sail.declaration.entity import lowercase
from bedrock.specification import Isa


@dataclass(frozen=True)
class Placed:
    """The index `index` in leaf `leaf` of class `class_value`, named `name`."""

    class_value: int
    leaf: int
    name: str
    index: CpuidIndex


def placed(isa: Isa) -> tuple[Placed, ...]:
    """Each index with result fields, in its leaf."""
    found = [
        Placed(declared.value, leaf.leaf, lowercase(f"{leaf.identity}_{index.identity}"), index)
        for declared in isa.all(CpuidClass)
        if declared.value is not None
        for leaf in declared.leaves
        for index in leaf.indices
    ]
    for unit in isa.units.elements:
        if unit.is_base or unit.availability is None:
            continue
        discovery = isa.cpuid_discovery(unit)
        found += [
            Placed(discovery.class_value, discovery.leaf_number, lowercase(f"{unit.identity}_{index.identity}"), index)
            for index in discovery.indices
        ]
    return tuple(item for item in found if item.index.layout is not None)


def name(isa: Isa, index: Path) -> str:
    """The name of the index at `index`, after its leaf."""
    return next(item.name for item in placed(isa) if item.index.path == index)
