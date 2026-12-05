"""NodeRoot: the node above the groups that start every path (`isa`, `elf`, `c`). It adds no name to a path."""

import pathlib
from collections.abc import Callable

from bedrock.declaration.error import LoadError, Problem
from bedrock.declaration.tree.node import Node
from bedrock.declaration.tree.node.declaration import DeclarationNode
from bedrock.declaration.tree.node.group import GroupNode
from bedrock.declaration.tree.placement import Placement


class NodeRoot(Node):
    def __init__(self) -> None:
        super().__init__("", None)

    @classmethod
    def load(cls, repository: pathlib.Path, *groups: type[GroupNode]) -> "NodeRoot":
        """The tree of `groups` and the groups they require, read from `repository`, parsed, resolved and checked."""
        root = cls()
        for group in _order_by_requirement(groups):
            group.load_into(Placement(repository, None, root), root)
        for stage, step in (
            ("parse", lambda node: node.parse_content()),
            ("resolve", lambda node: node.resolve_references(root)),
            ("check", lambda node: node.check(root)),
        ):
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


def _run_stage(root: Node, stage: str, step: Callable[[DeclarationNode], None]) -> None:
    problems: list[Problem] = []
    # A stage may add nodes (members), so the declarations are listed before any of them runs.
    for node in [node for node in root.walk() if isinstance(node, DeclarationNode)]:
        try:
            step(node)
        except (ValueError, LookupError, TypeError) as error:
            problems.append(Problem(node.compute_path(), tuple(s.file for s in node.sources), str(error)))
    if problems:
        raise LoadError(stage, tuple(problems))
