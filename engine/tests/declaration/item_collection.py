from pathlib import Path

import pytest

from bedrock.declaration.directory import DirectoryDeclaration
from bedrock.declaration.item_collection import GenericItemCollectionDeclaration
from bedrock.declaration.load_error import DeclarationLoadError
from bedrock.declaration.main import load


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
