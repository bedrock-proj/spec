from pathlib import Path

import pytest
from pydantic import ValidationError

from bedrock.declaration.directory_collection import DirectoryCollectionDeclaration
from bedrock.declaration.main import load
from tests.specification import SPECIFICATION, read_yaml

# Every YAML file whose root is a list is a list file.
FILES = sorted(
    path
    for root in ("isa", "elf", "c/abi")
    for path in (SPECIFICATION / root).rglob("*.yaml")
    if "engine" not in path.relative_to(SPECIFICATION).parts and isinstance(read_yaml(path), list)
)


def test_list_files() -> None:
    assert len(FILES) == 73


@pytest.mark.parametrize("path", FILES, ids=lambda path: str(path.relative_to(SPECIFICATION)))
def test_every_list_file_reads(path: Path) -> None:
    load(DirectoryCollectionDeclaration, path)


def test_keeps_the_order() -> None:
    names = load(DirectoryCollectionDeclaration, SPECIFICATION / "isa/instructions/instruction.yaml").names
    assert names[:3] == ["ABS", "ADC", "ADD"]


def test_rejects_a_name_written_twice() -> None:
    with pytest.raises(ValidationError, match="written twice"):
        DirectoryCollectionDeclaration.model_validate(["A", "B", "A"])


def test_rejects_a_mapping_item() -> None:
    with pytest.raises(ValidationError):
        DirectoryCollectionDeclaration.model_validate([{"name": "A"}])
