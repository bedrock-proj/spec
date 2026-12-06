from pathlib import Path

import pytest
from pydantic import ValidationError

from bedrock.declaration.main import load
from bedrock.declaration.range import InclusiveRangeDeclaration
from bedrock.isa.declaration.cpuid.index.field.number.fixed import CpuidIndexFixedNumberBitLayoutFieldDeclaration
from bedrock.isa.declaration.cpuid.index.field.number.main import CpuidIndexNumberBitLayoutFieldDeclaration
from bedrock.isa.declaration.cpuid.index.field.number.restricted import (
    CpuidIndexRestrictedNumberBitLayoutFieldDeclaration,
)
from bedrock.isa.declaration.cpuid.index.field.number.tbd import CpuidIndexTbdNumberBitLayoutFieldDeclaration
from bedrock.isa.declaration.cpuid.index.field.predicate import CpuidIndexPredicateBitLayoutFieldDeclaration
from bedrock.isa.declaration.cpuid.index.main import CpuidIndexDeclaration
from tests.specification import ISA, item_files

FILES = item_files(ISA.rglob("index.yaml"))


DESCRIPTORS = ISA / "cpuid/IMPLEMENTATION/CACHE_TOPOLOGY/DESCRIPTORS/index.yaml"


def test_indices_of_every_module() -> None:
    assert len(FILES) == 19


@pytest.mark.parametrize("path", FILES, ids=lambda path: str(path.relative_to(ISA)))
def test_every_index_reads(path: Path) -> None:
    load(CpuidIndexDeclaration, path)


def test_indices_are_a_set() -> None:
    assert load(CpuidIndexDeclaration, DESCRIPTORS).indices.ranges == frozenset(
        (InclusiveRangeDeclaration[int](start=2, end=0xFFFF),)
    )


def _fields(path: Path) -> dict[str, object]:
    return {field.name: field for field in load(CpuidIndexDeclaration, path).layout.fields}


def test_number_shapes() -> None:
    fields = _fields(DESCRIPTORS)
    level = fields["LEVEL"]
    assert isinstance(level, CpuidIndexRestrictedNumberBitLayoutFieldDeclaration)
    assert level.allowed.ranges == frozenset((InclusiveRangeDeclaration[int](start=1),))
    assert isinstance(fields["SHARING_ID"], CpuidIndexTbdNumberBitLayoutFieldDeclaration)
    kind = fields["TYPE"]
    assert type(kind) is CpuidIndexNumberBitLayoutFieldDeclaration and kind.values is not None


def test_fixed_value() -> None:
    fields = _fields(ISA / "cpuid/BASE/IDENTITY/IDENTITY/index.yaml")
    fixed = fields["ARCHITECTURE_ID"]
    assert isinstance(fixed, CpuidIndexFixedNumberBitLayoutFieldDeclaration) and fixed.value == 0


def test_predicates() -> None:
    fields = _fields(ISA / "cpuid/BASE/INSTRUCTIONS/FEATURES/index.yaml")
    assert all(isinstance(field, CpuidIndexPredicateBitLayoutFieldDeclaration) for field in fields.values())


def _index(field: dict[str, object]) -> object:
    layout = {"pattern": "A", "fields": [{"name": "A", "letter": "A", "description": "d", **field}]}
    return {"description": "d", "indices": 1, "layout": layout}


@pytest.mark.parametrize(
    "field",
    [
        {},
        {"kind": "offset"},
        {"kind": "number", "value": 0, "tbd": True},
        {"kind": "number", "value": 0, "allowed": [0, 1]},
        {"kind": "number", "tbd": False},
        {"kind": "predicate", "value": 0},
        {"kind": "predicate", "allowed": [0, 1]},
    ],
    ids=[
        "no_kind",
        "unknown_kind",
        "value_and_tbd",
        "value_and_allowed",
        "tbd_false",
        "fixed_predicate",
        "restricted_predicate",
    ],
)
def test_rejects_a_field_shape(field: dict[str, object]) -> None:
    with pytest.raises(ValidationError):
        CpuidIndexDeclaration.model_validate(_index(field))
