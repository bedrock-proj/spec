from pathlib import Path

import pytest
from pydantic import ValidationError

from bedrock.declaration.main import load
from bedrock.declaration.reference import SpecificationReferenceDeclaration
from bedrock.isa.declaration.register.group import RegisterGroupDeclaration
from tests.specification import ISA, read_mapping

# A group directory of an extension that adds to a base group has a `group.yaml` that writes `augments`.
FILES = sorted(path for path in ISA.rglob("group.yaml") if "augments" not in read_mapping(path))


def test_groups_of_every_module() -> None:
    assert len(FILES) == 12


@pytest.mark.parametrize("path", FILES, ids=lambda path: str(path.relative_to(ISA)))
def test_every_group_reads(path: Path) -> None:
    load(RegisterGroupDeclaration, path.parent)


def test_width_forms() -> None:
    assert load(RegisterGroupDeclaration, ISA / "registers/GENERAL").width == 64
    width = load(RegisterGroupDeclaration, ISA / "extensions/VECTOR/registers/VECTOR").width
    assert isinstance(width, SpecificationReferenceDeclaration) and width.members == ("MAX_VLEN",)


def test_notation() -> None:
    notation = load(RegisterGroupDeclaration, ISA / "registers/GENERAL").notation
    assert notation is not None and (notation.single, notation.pair) == ("Rn", "PAIRn")


def test_rejects_a_notation_without_single() -> None:
    data = read_mapping(ISA / "registers/GENERAL/group.yaml")
    with pytest.raises(ValidationError):
        RegisterGroupDeclaration.model_validate({**data, "notation": {"pair": "PAIRn"}})
