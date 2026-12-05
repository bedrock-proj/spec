"""The CPUID results: for each index, the selectors that read it and the value of each field of its result. A field
that the declaration fixes reads as that value; any other field, and each predicate that is not fixed, reads from a
hand-written function of the implementation. The base unit opens the result function and each unit adds the indices
it declares.
"""

from __future__ import annotations

from dataclasses import dataclass

from bedrock.cpuid import SELECTOR, selector
from bedrock.cpuid.field import PredicateField
from bedrock.sail.cpuid.field.predicate import configured, function
from bedrock.sail.cpuid.leaf import Placed, placed
from bedrock.sail.declaration.entity import identifier
from bedrock.sail.layout import Bitfield, bitfield
from bedrock.specification import Isa
from bedrock.unit import Unit

_CLASS, _LEAF, _INDEX = SELECTOR


@dataclass(frozen=True)
class CpuidResultFunction:
    """The result function of a selector, each index adding a clause: opened by the base unit."""

    width: int


@dataclass(frozen=True)
class Predicate:
    """The function `function` that says whether a predicate holds: `fixed` when the declaration fixes it, else
    the implementation's `configured`.
    """

    function: str
    fixed: bool | None
    configured: str


@dataclass(frozen=True)
class ResultField:
    """A field of the result: `value` when the declaration fixes it, else the implementation's `read`."""

    name: str
    width: int
    value: int | None
    read: str


@dataclass(frozen=True)
class CpuidIndexSail:
    function: str
    bitfield: str
    width: int
    prefix: int
    prefix_width: int
    prefix_msb: int
    prefix_lsb: int
    index_msb: int
    index_width: int
    start: int
    end: int
    predicates: tuple[Predicate, ...]
    fields: tuple[ResultField, ...]


def result_function(isa: Isa, unit: Unit) -> tuple[CpuidResultFunction, ...]:
    """The result function, when `unit` is the base unit."""
    return (CpuidResultFunction(isa.word_bits),) if unit.is_base else ()


def _sail(isa: Isa, item: Placed) -> CpuidIndexSail:
    index = item.index
    assert index.layout is not None
    predicates: list[Predicate] = []
    fields: list[ResultField] = []
    for _, field in index.layout.labelled():
        spelled = identifier(field.identity)
        if isinstance(field, PredicateField):
            predicates.append(
                Predicate(
                    function(isa, field), None if field.value is None else field.value == 1, configured(isa, field)
                )
            )
        fields.append(ResultField(spelled, field.width, field.value, f"cpuid_field_{item.name}_{spelled}"))
    span = index.span
    return CpuidIndexSail(
        function=f"read_cpuid_{item.name}",
        bitfield=f"cpuid_{item.name}_bits",
        width=isa.word_bits,
        prefix=selector(item.class_value, item.leaf) >> _LEAF.lsb,
        prefix_width=_CLASS.msb - _LEAF.lsb + 1,
        prefix_msb=_CLASS.msb,
        prefix_lsb=_LEAF.lsb,
        index_msb=_INDEX.msb,
        index_width=_INDEX.msb - _INDEX.lsb + 1,
        start=span.start,
        end=span.end,
        predicates=tuple(predicates),
        fields=tuple(fields),
    )


def indices(isa: Isa, unit: Unit) -> tuple[CpuidIndexSail, ...]:
    """The result of each CPUID index that `unit` declares."""
    return tuple(_sail(isa, item) for item in placed(isa) if isa.unit_of(item.index) is unit)


def bitfields(isa: Isa, unit: Unit) -> tuple[Bitfield, ...]:
    """The bitfield `cpuid_<leaf>_<index>_bits` of each CPUID index, with the fields that `unit` declares."""
    return tuple(
        found
        for item in placed(isa)
        for found in bitfield(isa, unit, item.index, f"cpuid_{item.name}_bits", item.index.layout)
    )
