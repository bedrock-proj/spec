from pathlib import Path

import pytest
from pydantic import ValidationError

from bedrock.declaration.layout.main import GenericBitLayoutPatternDeclaration
from bedrock.declaration.main import load
from bedrock.declaration.range import InclusiveRangeDeclaration
from bedrock.isa.declaration.cpuid.index import CpuidIndexBitLayoutFieldDeclaration, CpuidIndexDeclaration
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


def _fields(path: Path) -> dict[str, CpuidIndexBitLayoutFieldDeclaration]:
    layout = load(CpuidIndexDeclaration, path).layout
    assert isinstance(layout, GenericBitLayoutPatternDeclaration)
    return {field.name: field for field in layout.fields}


def test_a_number_is_restricted_undecided_or_named() -> None:
    fields = _fields(DESCRIPTORS)
    level = fields["LEVEL"]
    assert level.kind == "number" and level.allowed is not None
    assert level.allowed.ranges == frozenset((InclusiveRangeDeclaration[int](start=1),))
    assert fields["SHARING_ID"].tbd
    assert fields["TYPE"].values


def test_fixed_value() -> None:
    assert _fields(ISA / "cpuid/BASE/IDENTITY/IDENTITY/index.yaml")["ARCHITECTURE_ID"].value == 0


def test_predicates() -> None:
    fields = _fields(ISA / "cpuid/BASE/INSTRUCTIONS/FEATURES/index.yaml")
    assert {field.kind for field in fields.values()} == {"predicate"}


@pytest.mark.parametrize("kind", ["offset", "presence"])
def test_rejects_a_kind_of_another_layout(kind: str) -> None:
    layout = {"pattern": "A", "fields": [{"name": "A", "letter": "A", "description": "d", "kind": kind}]}
    with pytest.raises(ValidationError):
        CpuidIndexDeclaration.model_validate({"description": "d", "indices": 1, "layout": layout})
