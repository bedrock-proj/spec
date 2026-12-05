"""NodeRoot: the entry to the declaration tree, holding the groups that start every path (`isa`, `elf`, `c`)."""

from bedrock.declaration.path import Path
from bedrock.declaration.tree.node import Node
from bedrock.declaration.tree.node.group import GroupNode


class NodeRoot:
    def __init__(self) -> None:
        self._groups: dict[str, GroupNode] = {}

    def add_group(self, group: GroupNode) -> GroupNode:
        if group.parent is not None:
            raise ValueError(f"{group.compute_path()} sits below another node, so it cannot start a path")
        if group.name in self._groups:
            raise ValueError(f"another group already starts the paths with {group.name!r}")
        self._groups[group.name] = group
        return group

    def find_node(self, path: Path) -> Node:
        first, *rest = path.declaration_parts
        if first not in self._groups:
            raise LookupError(f"no path starts with {first!r}")
        node: Node = self._groups[first]
        for part in rest:
            node = node.find_child(part, inner=False)
        for name in path.inner_names:
            node = node.find_child(name, inner=True)
        return node
