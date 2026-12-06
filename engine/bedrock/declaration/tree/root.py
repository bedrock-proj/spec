"""NodeRoot: the node above the groups that start every path (`isa`, `elf`, `c`). It adds no name to a path."""

import pathlib
from collections.abc import Callable

from bedrock.declaration.error import LoadError, NotFound, Problem, ReferenceKindError, Stage
from bedrock.declaration.path import Path
from bedrock.declaration.tree.node import Node
from bedrock.declaration.tree.node.declaration import DeclarationNode
from bedrock.declaration.tree.node.group import GroupNode
from bedrock.declaration.tree.placement import Placement

type _Step = Callable[[DeclarationNode, Node], None]

_DATA_ERRORS = (ValueError, NotFound, ReferenceKindError)
"""What a stage reports as a problem of the declarations. Any other exception is a bug and propagates unchanged."""


class NodeRoot(Node):
    def __init__(self) -> None:
        super().__init__("", None)

    @classmethod
    def load(cls, repository: pathlib.Path, *groups: type[GroupNode]) -> "NodeRoot":
        """The tree of `groups` and the groups they require, read from `repository`, parsed, resolved and checked."""
        root = cls()
        ordered = _order_by_requirement(groups)
        for group in ordered:
            group.load_into(Placement(repository, None, root), root)
        _require_groups(root, repository, ordered)
        for stage, step in _STAGES:
            _run_stage(root, stage, step)
        return root

    def _add_name_to(self, declaration_parts: list[str], inner_names: list[str]) -> None:
        pass


def _order_by_requirement(groups: tuple[type[GroupNode], ...]) -> list[type[GroupNode]]:
    """`groups` and what they require, each once, a group after the groups it requires."""
    ordered: list[type[GroupNode]] = []
    visiting: list[type[GroupNode]] = []

    def visit(group: type[GroupNode]) -> None:
        if group in ordered:
            return
        if group in visiting:
            cycle = " -> ".join(g.__name__ for g in [*visiting[visiting.index(group) :], group])
            raise ValueError(f"requires forms a cycle: {cycle}")
        visiting.append(group)
        for required in group.requires:
            visit(required)
        visiting.pop()
        ordered.append(group)

    for group in groups:
        visit(group)
    return ordered


def _require_groups(root: Node, repository: pathlib.Path, groups: list[type[GroupNode]]) -> None:
    """Reject the placement if a group that the load asked for, or that one requires, has no directory."""
    problems: list[Problem] = []
    for group in groups:
        if not isinstance(root.get_child(group.directory_name), group):
            directory = repository / group.directory_name
            error = NotFound(f"{group.__name__} has no directory {directory}")
            problems.append(Problem(Path((group.directory_name,)), (), str(error), error))
    if problems:
        raise LoadError("place", tuple(problems)) from problems[0].error


def _parse(node: DeclarationNode, root: Node) -> None:
    node.parse_content()


def _resolve(node: DeclarationNode, root: Node) -> None:
    node.resolve_references(root)


def _check(node: DeclarationNode, root: Node) -> None:
    node.check(root)


_STAGES: tuple[tuple[Stage, _Step], ...] = (("parse", _parse), ("resolve", _resolve), ("check", _check))


def _run_stage(root: Node, stage: Stage, step: _Step) -> None:
    problems: list[Problem] = []
    # A stage may add nodes (members), so the declarations are listed before any of them runs.
    for node in [node for node in root.walk() if isinstance(node, DeclarationNode)]:
        try:
            step(node, root)
        except _DATA_ERRORS as error:
            problems.append(Problem(node.compute_path(), tuple(s.file for s in node.sources), str(error), error))
    if problems:
        raise LoadError(stage, tuple(problems)) from problems[0].error
