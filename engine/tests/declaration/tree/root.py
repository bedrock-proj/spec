import dataclasses
import pathlib
from collections.abc import Callable
from typing import ClassVar

import pytest
from pydantic import BaseModel, field_validator

from bedrock.declaration.content import CONTENT_CONFIG
from bedrock.declaration.error import LoadError
from bedrock.declaration.path import Path
from bedrock.declaration.reference import Reference
from bedrock.declaration.tree.node import Node
from bedrock.declaration.tree.node.collection import CollectionNode
from bedrock.declaration.tree.node.declaration import DeclarationNode
from bedrock.declaration.tree.node.declaration.file import FileDeclarationNode
from bedrock.declaration.tree.node.group import GroupNode
from bedrock.declaration.tree.placement import Placement
from bedrock.declaration.tree.root import NodeRoot

WriteFiles = Callable[[dict[str, str]], pathlib.Path]


class Item(BaseModel):
    model_config = CONTENT_CONFIG
    value: int


class Pair(BaseModel):
    model_config = CONTENT_CONFIG
    value: int
    other: int | None = None


class One(FileDeclarationNode[Item]):
    file_name = "one.yaml"


class Two(FileDeclarationNode[Item]):
    file_name = "two.yaml"


class Checked(FileDeclarationNode[Item]):
    file_name = "checked.yaml"
    checked: ClassVar[list[str]] = []

    def check(self, root: Node) -> None:
        Checked.checked.append(str(self.compute_path()))


class Merged(FileDeclarationNode[Pair]):
    file_name = "merged.yaml"
    merges = True


class Target(FileDeclarationNode[Item]):
    file_name = "target.yaml"


class User(BaseModel):
    model_config = CONTENT_CONFIG
    target: Reference[Target]


class UserDeclaration(FileDeclarationNode[User]):
    file_name = "user.yaml"
    read: ClassVar[list[int]] = []

    def check(self, root: Node) -> None:
        UserDeclaration.read.append(self.content.target.target.content.value)


class WithExtension:
    """Loads `Merged` from the directory, then again from its `ext` directory as an extension's addition."""

    @classmethod
    def load_into(cls, placement: Placement, parent: Node) -> None:
        Merged.load_into(placement, parent)
        Merged.load_into(dataclasses.replace(placement, directory=placement.directory / "ext", base=parent), parent)


class A(GroupNode):
    directory_name = "a"
    contents = (One, Two, Checked, WithExtension, Target)


class B(GroupNode):
    directory_name = "b"
    requires = (A,)
    contents = (UserDeclaration,)


class C(GroupNode):
    directory_name = "c"
    requires = (B,)


class X(GroupNode):
    directory_name = "x"


class Y(GroupNode):
    directory_name = "y"
    requires = (X,)


X.requires = (Y,)


def make_directory(write_files: WriteFiles, files: dict[str, str] | None = None) -> pathlib.Path:
    return write_files(
        {"a/target.yaml": "value: 7\n", "c/keep": "", "b/user.yaml": "target: a/target\n", **(files or {})}
    )


def test_path_finds_its_node(sample_tree: tuple[NodeRoot, dict[str, Node]], sample_path: str) -> None:
    root, nodes = sample_tree
    assert root.find_node(Path.parse(sample_path)) is nodes[sample_path]


@pytest.mark.parametrize(
    "text",
    [
        pytest.param("isa/cpuid/classes/IMPLEMENTATION/leaves/ADDRESS_WIDTHS", id="unaddressed collection as a part"),
        pytest.param("isa/page_table/LEAF", id="member as a declaration part"),
        pytest.param("isa/registers#GENERAL", id="declaration as an inner name"),
        pytest.param("isa/registers/GENERAL/R1", id="missing node"),
    ],
)
def test_path_that_names_no_node_is_rejected(sample_tree: tuple[NodeRoot, dict[str, Node]], text: str) -> None:
    root, _ = sample_tree
    with pytest.raises(LookupError):
        root.find_node(Path.parse(text))


def test_same_name_in_two_unaddressed_collections_is_ambiguous(
    addressed: type[CollectionNode], unaddressed: type[CollectionNode]
) -> None:
    root = NodeRoot()
    group = DeclarationNode("GENERAL", addressed("registers", GroupNode("isa", root)))
    DeclarationNode("R0", unaddressed("register", group))
    DeclarationNode("R0", unaddressed("alias", group))
    with pytest.raises(LookupError):
        root.find_node(Path.parse("isa/registers/GENERAL/R0"))


def test_path_that_starts_with_no_group_is_rejected(sample_tree: tuple[NodeRoot, dict[str, Node]]) -> None:
    root, _ = sample_tree
    with pytest.raises(LookupError):
        root.find_node(Path.parse("elf/got"))


def test_same_group_name_twice_under_the_root_is_rejected() -> None:
    root = NodeRoot()
    GroupNode("isa", root)
    with pytest.raises(ValueError, match="appears twice"):
        GroupNode("isa", root)


def test_load_places_required_groups_first(write_files: WriteFiles) -> None:
    root = NodeRoot.load(make_directory(write_files), C)
    assert [child.name for child in root.children] == ["a", "b", "c"]


def test_group_requested_twice_or_required_is_loaded_once(write_files: WriteFiles) -> None:
    root = NodeRoot.load(make_directory(write_files), C, A, C)
    assert [child.name for child in root.children] == ["a", "b", "c"]


def test_requires_cycle_is_rejected(write_files: WriteFiles) -> None:
    with pytest.raises(ValueError, match="cycle"):
        NodeRoot.load(write_files({}), X)


def test_parse_problems_are_collected_from_every_declaration(write_files: WriteFiles) -> None:
    Checked.checked.clear()
    directory = make_directory(
        write_files, {"a/one.yaml": "value: x\n", "a/two.yaml": "value: y\n", "a/checked.yaml": "value: 1\n"}
    )
    with pytest.raises(LoadError) as raised:
        NodeRoot.load(directory, A)
    assert (raised.value.stage, len(raised.value.problems), Checked.checked) == ("parse", 2, [])
    assert {problem.path.declaration_parts for problem in raised.value.problems} == {("a", "one"), ("a", "two")}
    assert "a/one" in str(raised.value)


def test_problem_of_a_merged_declaration_names_every_source(write_files: WriteFiles) -> None:
    directory = make_directory(write_files, {"a/merged.yaml": "value: 1\n", "a/ext/merged.yaml": "other: text\n"})
    with pytest.raises(LoadError) as raised:
        NodeRoot.load(directory, A)
    assert raised.value.problems[0].files == (directory / "a/merged.yaml", directory / "a/ext/merged.yaml")


def test_check_runs_after_every_reference_is_resolved(write_files: WriteFiles) -> None:
    UserDeclaration.read.clear()
    NodeRoot.load(make_directory(write_files), B)
    assert UserDeclaration.read == [7]


def test_unresolvable_reference_is_a_resolve_problem(write_files: WriteFiles) -> None:
    directory = make_directory(write_files, {"b/user.yaml": "target: a/missing\n"})
    with pytest.raises(LoadError) as raised:
        NodeRoot.load(directory, B)
    assert (raised.value.stage, len(raised.value.problems)) == ("resolve", 1)


class Buggy(BaseModel):
    model_config = CONTENT_CONFIG
    value: int

    @field_validator("value")
    @classmethod
    def _look_up(cls, value: int) -> int:
        table: dict[str, int] = {}
        return table["typo"]


class BuggyDeclaration(FileDeclarationNode[Buggy]):
    file_name = "buggy.yaml"


class WithBug(GroupNode):
    directory_name = "a"
    contents = (BuggyDeclaration,)


def test_bug_in_a_model_propagates_unchanged(write_files: WriteFiles) -> None:
    directory = make_directory(write_files, {"a/buggy.yaml": "value: 1\n"})
    with pytest.raises(KeyError, match="typo"):
        NodeRoot.load(directory, WithBug)


def test_problem_keeps_the_error_and_its_traceback(write_files: WriteFiles) -> None:
    directory = make_directory(write_files, {"a/one.yaml": "value: x\n"})
    with pytest.raises(LoadError) as raised:
        NodeRoot.load(directory, A)
    [problem] = raised.value.problems
    assert isinstance(problem.error, ValueError)
    assert problem.error.__traceback__ is not None
    assert raised.value.__cause__ is problem.error


def test_error_counts_its_problems_in_words(write_files: WriteFiles) -> None:
    directory = make_directory(write_files, {"a/one.yaml": "value: x\n"})
    with pytest.raises(LoadError) as raised:
        NodeRoot.load(directory, A)
    assert str(raised.value).splitlines()[0] == "parse found 1 problem"
    directory = make_directory(write_files, {"a/one.yaml": "value: x\n", "a/two.yaml": "value: y\n"})
    with pytest.raises(LoadError) as raised:
        NodeRoot.load(directory, A)
    assert str(raised.value).splitlines()[0] == "parse found 2 problems"


def test_missing_requested_group_is_a_place_problem(write_files: WriteFiles, tmp_path: pathlib.Path) -> None:
    with pytest.raises(LoadError) as raised:
        NodeRoot.load(tmp_path / "nowhere", A)
    [problem] = raised.value.problems
    assert (raised.value.stage, str(problem.path)) == ("place", "a")
    assert str(tmp_path / "nowhere" / "a") in problem.message


def test_missing_required_group_is_a_place_problem(write_files: WriteFiles) -> None:
    directory = write_files({"b/user.yaml": "target: a/target\n"})
    with pytest.raises(LoadError) as raised:
        NodeRoot.load(directory, B)
    assert raised.value.stage == "place"
    assert [str(problem.path) for problem in raised.value.problems] == ["a"]


class Failing(FileDeclarationNode[Item]):
    file_name = "failing.yaml"

    def check(self, root: Node) -> None:
        raise ValueError(f"value {self.content.value} is not allowed")


class WithFailingCheck(GroupNode):
    directory_name = "a"
    contents = (Failing,)


def test_check_problem_is_a_check_problem(write_files: WriteFiles) -> None:
    directory = make_directory(write_files, {"a/failing.yaml": "value: 3\n"})
    with pytest.raises(LoadError, match="value 3 is not allowed") as raised:
        NodeRoot.load(directory, WithFailingCheck)
    assert (raised.value.stage, len(raised.value.problems)) == ("check", 1)


def test_resolve_problem_stops_before_check(write_files: WriteFiles) -> None:
    UserDeclaration.read.clear()
    Checked.checked.clear()
    directory = make_directory(write_files, {"b/user.yaml": "target: a/missing\n", "a/checked.yaml": "value: 1\n"})
    with pytest.raises(LoadError):
        NodeRoot.load(directory, B)
    assert (UserDeclaration.read, Checked.checked) == ([], [])


class Table(BaseModel):
    model_config = CONTENT_CONFIG
    targets: dict[str, Reference[Target]]


class TableDeclaration(FileDeclarationNode[Table]):
    file_name = "table.yaml"


class WithTable(GroupNode):
    directory_name = "b"
    requires = (A,)
    contents = (TableDeclaration,)


def test_reference_in_a_mapping_is_resolved(write_files: WriteFiles) -> None:
    root = NodeRoot.load(make_directory(write_files, {"b/table.yaml": "targets:\n  first: a/target\n"}), WithTable)
    table = root.find_node(Path.parse("b/table"))
    assert isinstance(table, TableDeclaration)
    assert table.content.targets["first"].target is root.find_node(Path.parse("a/target"))


def test_content_before_parsing_names_the_declaration() -> None:
    one = One("one", GroupNode("a", NodeRoot()))
    with pytest.raises(RuntimeError, match="a/one"):
        _ = one.content
