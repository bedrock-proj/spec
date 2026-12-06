from collections import Counter
from pathlib import Path
from typing import Annotated, Generic, TypeVar

import pytest
from pydantic import Discriminator, Tag, TypeAdapter, ValidationError

from bedrock.declaration.child import Child
from bedrock.declaration.directory import DirectoryDeclaration
from bedrock.declaration.key_discriminator import KeyDiscriminator
from bedrock.declaration.load_error import DeclarationLoadError
from bedrock.declaration.main import load, validate
from tests.specification import files_read


class _Leaf(DirectoryDeclaration):
    FILE = "leaf.yaml"

    x: int


class _Parent(DirectoryDeclaration):
    FILE = None

    leaf: Annotated[_Leaf, Child("a")]


class _OptionalParent(DirectoryDeclaration):
    FILE = None

    leaf: Annotated[_Leaf | None, Child("a", optional=True)]


class _FiledParent(DirectoryDeclaration):
    FILE = "parent.yaml"

    leaf: Annotated[_Leaf, Child("a")]


class _Middle(DirectoryDeclaration):
    FILE = "middle.yaml"

    y: int
    leaf: Annotated[_Leaf, Child("c")]


class _Tree(DirectoryDeclaration):
    FILE = None

    first: Annotated[_Leaf, Child("a")]
    second: Annotated[_Middle, Child("b")]


class _FiledTree(DirectoryDeclaration):
    FILE = "tree.yaml"

    first: Annotated[_Leaf, Child("a")]
    second: Annotated[_Leaf, Child("b")]


class _OtherLeaf(DirectoryDeclaration):
    FILE = "leaf.yaml"

    y: int


class _UnionParent(DirectoryDeclaration):
    FILE = None

    leaf: Annotated[
        Annotated[_Leaf, Tag("x")] | Annotated[_OtherLeaf, Tag("y")],
        Discriminator(KeyDiscriminator({"y": _OtherLeaf}, default="x")),
        Child("a"),
    ]


class _ExactUnionParent(DirectoryDeclaration):
    FILE = None

    leaf: Annotated[
        Annotated[_Leaf, Tag("x")] | Annotated[_OtherLeaf, Tag("y")],
        Discriminator(KeyDiscriminator({"x": _Leaf, "y": _OtherLeaf})),
        Child("a"),
    ]


ChildT = TypeVar("ChildT", bound=DirectoryDeclaration, covariant=True)


class _GenericHolder(DirectoryDeclaration, Generic[ChildT]):  # noqa: UP046
    FILE = None

    required: Annotated[ChildT, Child("a")]
    optional: Annotated[ChildT | None, Child("b", optional=True)]


class _Holder(_GenericHolder[_Leaf]):
    pass


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)


def _notes(caught: DeclarationLoadError) -> list[str]:
    return [note for error in caught.exceptions for note in error.__notes__]


def test_reads_a_required_child(tmp_path: Path) -> None:
    _write(tmp_path / "a/leaf.yaml", "x: 1\n")
    assert load(_Parent, tmp_path).leaf.x == 1


def test_an_absent_optional_child_is_none(tmp_path: Path) -> None:
    assert load(_OptionalParent, tmp_path).leaf is None


def test_an_absent_required_child_is_an_error_naming_its_path(tmp_path: Path) -> None:
    with pytest.raises(DeclarationLoadError) as caught:
        load(_Parent, tmp_path)
    (error,) = caught.value.exceptions
    assert f"no file {tmp_path / 'a/leaf.yaml'}" in str(error)
    assert _notes(caught.value) == [str(tmp_path / "a/leaf.yaml")]


def test_an_absent_root_file_is_an_error_naming_its_path(tmp_path: Path) -> None:
    with pytest.raises(DeclarationLoadError) as caught:
        load(_Leaf, tmp_path)
    (error,) = caught.value.exceptions
    assert f"no file {tmp_path / 'leaf.yaml'}" in str(error)
    assert _notes(caught.value) == [str(tmp_path / "leaf.yaml")]


def test_reads_the_children_of_a_closed_open_frame(tmp_path: Path) -> None:
    _write(tmp_path / "a/leaf.yaml", "x: 1\n")
    holder = load(_Holder, tmp_path)
    assert holder.required.x == 1
    assert holder.optional is None


def test_rejects_an_optional_mark_on_a_child_that_is_not_optional() -> None:
    with pytest.raises(TypeError, match="optional child is written"):
        TypeAdapter(Annotated[_Leaf, Child("a", optional=True)])


def test_rejects_an_optional_child_without_the_optional_mark() -> None:
    with pytest.raises(TypeError, match="is marked `optional=True`"):
        TypeAdapter(Annotated[_Leaf | None, Child("a")])


def test_rejects_a_child_that_is_not_a_directory_declaration() -> None:
    with pytest.raises(TypeError, match="a child is a DirectoryDeclaration"):
        TypeAdapter(Annotated[int, Child("a")])


def test_a_broken_optional_child_is_reported(tmp_path: Path) -> None:
    _write(tmp_path / "a/leaf.yaml", "x: one\n")
    with pytest.raises(DeclarationLoadError) as caught:
        load(_OptionalParent, tmp_path)
    assert _notes(caught.value) == [str(tmp_path / "a/leaf.yaml")]


def test_rejects_a_child_written_as_a_yaml_key(tmp_path: Path) -> None:
    _write(tmp_path / "parent.yaml", "leaf: {x: 1}\n")
    _write(tmp_path / "a/leaf.yaml", "x: 1\n")
    with pytest.raises(DeclarationLoadError) as caught:
        load(_FiledParent, tmp_path)
    assert _notes(caught.value) == [str(tmp_path / "parent.yaml")]


def test_reports_every_broken_file(tmp_path: Path) -> None:
    _write(tmp_path / "a/leaf.yaml", "x: one\n")
    _write(tmp_path / "b/middle.yaml", "y: 2\n")
    _write(tmp_path / "b/c/leaf.yaml", "x: two\n")
    with pytest.raises(DeclarationLoadError) as caught:
        load(_Tree, tmp_path)
    assert all(isinstance(error, ValidationError) for error in caught.value.exceptions)
    assert _notes(caught.value) == [str(tmp_path / "a/leaf.yaml"), str(tmp_path / "b/c/leaf.yaml")]


def _own_lines(directory: Path, second: str) -> list[tuple[str, tuple[int | str, ...], str]]:
    # The lines of `tree.yaml`'s own error, which writes its child `first` as a key, with `b/leaf.yaml` as `second`.
    _write(directory / "tree.yaml", "first: {x: 1}\n")
    _write(directory / "b/leaf.yaml", second)
    with pytest.raises(DeclarationLoadError) as caught:
        load(_FiledTree, directory)
    *_, own = caught.value.exceptions
    assert isinstance(own, ValidationError)
    assert own.__notes__ == [str(directory / "tree.yaml")]
    return [(line["type"], line["loc"], line["msg"]) for line in own.errors()]


def test_an_error_keeps_its_type_beside_a_dropped_child_failure(tmp_path: Path) -> None:
    alone = _own_lines(tmp_path / "alone", "x: 2\n")
    beside = _own_lines(tmp_path / "beside", "x: two\n")
    assert alone == beside == [("value_error", ("first",), "Value error, a child is read from its own file")]


def test_reports_a_file_that_is_not_yaml(tmp_path: Path) -> None:
    _write(tmp_path / "a/leaf.yaml", "x: [1\n")
    _write(tmp_path / "b/middle.yaml", "y: 2\n")
    _write(tmp_path / "b/c/leaf.yaml", "x: two\n")
    with pytest.raises(DeclarationLoadError) as caught:
        load(_Tree, tmp_path)
    assert _notes(caught.value) == [str(tmp_path / "a/leaf.yaml"), str(tmp_path / "b/c/leaf.yaml")]


def test_a_child_without_a_directory_is_an_error() -> None:
    with pytest.raises(ValidationError, match="no directory to read children from") as caught:
        validate(_Parent, {})
    # The input of a child field is its default, which reads the same in every report.
    assert "input_value=Ellipsis" in str(caught.value)


def test_validate_reads_children_from_its_directory(tmp_path: Path) -> None:
    _write(tmp_path / "c/leaf.yaml", "x: 1\n")
    assert validate(_Middle, {"y": 2}, tmp_path).leaf.x == 1


def test_validate_reports_a_broken_child_with_its_own_errors(tmp_path: Path) -> None:
    _write(tmp_path / "c/leaf.yaml", "x: one\n")
    with pytest.raises(DeclarationLoadError) as caught:
        validate(_Middle, {"y": "two"}, tmp_path)
    assert _notes(caught.value) == [str(tmp_path / "c/leaf.yaml"), str(tmp_path)]
    # The parent's error keeps its own line, without the one its failed child put in its field.
    _, own = caught.value.exceptions
    assert isinstance(own, ValidationError)
    assert [line["loc"] for line in own.errors()] == [("y",)]


def test_validate_raises_its_own_error_when_every_child_reads(tmp_path: Path) -> None:
    _write(tmp_path / "c/leaf.yaml", "x: 1\n")
    with pytest.raises(ValidationError):
        validate(_Middle, {"y": "two"}, tmp_path)


def test_a_union_child_takes_the_branch_its_key_marks(tmp_path: Path) -> None:
    _write(tmp_path / "x/a/leaf.yaml", "x: 1\n")
    _write(tmp_path / "y/a/leaf.yaml", "y: 2\n")
    leaf = load(_UnionParent, tmp_path / "x").leaf
    assert type(leaf) is _Leaf and leaf.x == 1
    other = load(_UnionParent, tmp_path / "y").leaf
    assert type(other) is _OtherLeaf and other.y == 2


def test_a_union_child_reads_its_file_once(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _write(tmp_path / "a/leaf.yaml", "y: 2\n")
    assert files_read(monkeypatch, _UnionParent, tmp_path) == Counter([tmp_path / "a/leaf.yaml"])


def test_a_union_child_that_no_branch_takes_is_its_file_error(tmp_path: Path) -> None:
    _write(tmp_path / "a/leaf.yaml", "x: 1\ny: 2\n")
    with pytest.raises(DeclarationLoadError) as caught:
        load(_ExactUnionParent, tmp_path)
    (error,) = caught.value.exceptions
    assert "the file is none of the declarations it can be" in str(error)
    assert _notes(caught.value) == [str(tmp_path / "a/leaf.yaml")]


def test_a_broken_union_child_is_reported_with_its_branch_errors(tmp_path: Path) -> None:
    _write(tmp_path / "a/leaf.yaml", "y: two\n")
    with pytest.raises(DeclarationLoadError) as caught:
        load(_UnionParent, tmp_path)
    (error,) = caught.value.exceptions
    assert isinstance(error, ValidationError)
    assert [line["loc"] for line in error.errors()] == [("y",)]
    assert _notes(caught.value) == [str(tmp_path / "a/leaf.yaml")]


def test_rejects_union_branches_with_different_files() -> None:
    with pytest.raises(TypeError, match="have the same FILE"):
        TypeAdapter(
            Annotated[
                Annotated[_Leaf, Tag("x")] | Annotated[_Middle, Tag("y")],
                Discriminator(KeyDiscriminator({"y": _Middle}, default="x")),
                Child("a"),
            ]
        )


def test_rejects_an_untagged_union_branch() -> None:
    with pytest.raises(TypeError, match="Annotated\\[ChildT, Tag"):
        TypeAdapter(Annotated[_Leaf | _OtherLeaf, Child("a")])


def test_rejects_a_union_child_without_a_discriminator() -> None:
    with pytest.raises(TypeError, match="discriminated by a function"):
        TypeAdapter(Annotated[Annotated[_Leaf, Tag("x")] | Annotated[_OtherLeaf, Tag("y")], Child("a")])


class _SubLeaf(_Leaf):
    pass


def test_rejects_a_union_branch_that_is_a_subclass_of_another() -> None:
    with pytest.raises(TypeError, match="subclass of another"):
        TypeAdapter(
            Annotated[
                Annotated[_Leaf, Tag("x")] | Annotated[_SubLeaf, Tag("y")],
                Discriminator(KeyDiscriminator({"y": _SubLeaf}, default="x")),
                Child("a"),
            ]
        )
