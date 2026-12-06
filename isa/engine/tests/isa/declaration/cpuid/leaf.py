from pathlib import Path

import pytest
from pydantic import ValidationError

from bedrock.declaration.main import load, validate
from bedrock.isa.declaration.cpuid.leaf import CpuidLeafDeclaration
from tests.specification import ISA, item_files, read_mapping

FILES = item_files(ISA.rglob("leaf.yaml"))


def test_leaves() -> None:
    assert len(FILES) == 10


@pytest.mark.parametrize("path", FILES, ids=lambda path: str(path.relative_to(ISA)))
def test_every_leaf_reads(path: Path) -> None:
    load(CpuidLeafDeclaration, path.parent)


def test_rejects_a_string_leaf() -> None:
    data = read_mapping(FILES[0])
    with pytest.raises(ValidationError):
        validate(CpuidLeafDeclaration, {**data, "leaf": "0"}, FILES[0].parent)
