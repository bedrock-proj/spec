from pathlib import Path

import pytest
from pydantic import ValidationError

from bedrock.declaration.main import load, validate
from bedrock.isa.declaration.register.group_augments import RegisterGroupAugmentsDeclaration
from tests.specification import ISA, read_mapping

FILES = sorted(path for path in ISA.rglob("group.yaml") if "augments" in read_mapping(path))


def test_augments_groups() -> None:
    assert [str(path.parent.relative_to(ISA)) for path in FILES] == [
        "extensions/CFI/registers/HIDDEN",
        "extensions/FP/registers/HIDDEN",
        "extensions/FP/registers/STATE",
        "extensions/VECTOR/registers/HIDDEN",
        "extensions/VECTOR/registers/STATE",
    ]


@pytest.mark.parametrize("path", FILES, ids=lambda path: str(path.relative_to(ISA)))
def test_every_augments_group_reads(path: Path) -> None:
    group = load(RegisterGroupAugmentsDeclaration, path.parent)
    assert group.augments.path == ("registers", path.parent.name)


def test_rejects_a_key_of_the_group() -> None:
    data = read_mapping(ISA / "extensions/FP/registers/STATE/group.yaml")
    with pytest.raises(ValidationError):
        validate(RegisterGroupAugmentsDeclaration, {**data, "width": 64})
