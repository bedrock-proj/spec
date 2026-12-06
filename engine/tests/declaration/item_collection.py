from pathlib import Path

import pytest
from pydantic import ValidationError

from bedrock.declaration.directory import DirectoryDeclaration
from bedrock.declaration.item_collection import GenericItemCollectionDeclaration
from bedrock.declaration.load_error import DeclarationLoadError
from bedrock.declaration.main import load, read_yaml, validate
from tests.specification import SPECIFICATION


class _Leaf(DirectoryDeclaration):
    FILE = "leaf.yaml"

    x: int


class _LeafCollection(GenericItemCollectionDeclaration[_Leaf]):
    FILE = "leaf_list.yaml"


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)


def test_reads_items_in_list_order(tmp_path: Path) -> None:
    _write(tmp_path / "leaf_list.yaml", "[B, A]\n")
    _write(tmp_path / "B/leaf.yaml", "x: 2\n")
    _write(tmp_path / "A/leaf.yaml", "x: 1\n")
    collection = load(_LeafCollection, tmp_path)
    assert list(collection.items) == ["B", "A"]
    assert [item.x for item in collection.items.values()] == [2, 1]
    assert collection.names == ["B", "A"]


def test_a_listed_item_without_its_file_is_an_error(tmp_path: Path) -> None:
    _write(tmp_path / "leaf_list.yaml", "[A, B]\n")
    _write(tmp_path / "A/leaf.yaml", "x: 1\n")
    with pytest.raises(DeclarationLoadError) as caught:
        load(_LeafCollection, tmp_path)
    (error,) = caught.value.exceptions
    assert "B/leaf.yaml" in str(error)


def test_reports_a_broken_item_under_its_own_path(tmp_path: Path) -> None:
    _write(tmp_path / "leaf_list.yaml", "[A, B]\n")
    _write(tmp_path / "A/leaf.yaml", "x: 1\n")
    _write(tmp_path / "B/leaf.yaml", "x: two\n")
    with pytest.raises(DeclarationLoadError) as caught:
        load(_LeafCollection, tmp_path)
    # The list file's own error held only the failure of its item `B`, and is dropped.
    (error,) = caught.value.exceptions
    assert error.__notes__ == [str(tmp_path / "B/leaf.yaml")]


def test_rejects_a_name_that_is_not_one_path_part(tmp_path: Path) -> None:
    _write(tmp_path / "leaf_list.yaml", '["", ".", "..", "A/B"]\n')
    _write(tmp_path / "A/B/leaf.yaml", "x: 1\n")
    _write(tmp_path / "leaf.yaml", "x: 1\n")
    with pytest.raises(DeclarationLoadError) as caught:
        load(_LeafCollection, tmp_path)
    (error,) = caught.value.exceptions
    assert isinstance(error, ValidationError)
    assert [line["loc"] for line in error.errors()] == [("items", name) for name in ("", ".", "..", "A/B")]
    assert {line["msg"] for line in error.errors()} == {"Value error, an item name is one plain path part"}


def test_rejects_a_name_written_twice(tmp_path: Path) -> None:
    _write(tmp_path / "leaf_list.yaml", "[A, A]\n")
    _write(tmp_path / "A/leaf.yaml", "x: 1\n")
    with pytest.raises(DeclarationLoadError) as caught:
        load(_LeafCollection, tmp_path)
    (error,) = caught.value.exceptions
    assert "written twice" in str(error)


def test_rejects_items_written_as_a_key(tmp_path: Path) -> None:
    _write(tmp_path / "leaf_list.yaml", "{names: [A], items: {A: A}}\n")
    _write(tmp_path / "A/leaf.yaml", "x: 1\n")
    with pytest.raises(DeclarationLoadError):
        load(_LeafCollection, tmp_path)


def test_rejects_a_mapping_item(tmp_path: Path) -> None:
    _write(tmp_path / "leaf_list.yaml", "[{name: A}]\n")
    with pytest.raises(DeclarationLoadError):
        load(_LeafCollection, tmp_path)


class _Bare(DirectoryDeclaration):
    FILE = None


class _BareCollection(GenericItemCollectionDeclaration[_Bare]):
    FILE = "bare_list.yaml"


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
    validate(_BareCollection, read_yaml(path), path.parent)


def test_keeps_the_order_of_a_list_file() -> None:
    path = SPECIFICATION / "isa/instructions/instruction.yaml"
    names = validate(_BareCollection, read_yaml(path), path.parent).names
    assert names[:3] == ["ABS", "ADC", "ADD"]
