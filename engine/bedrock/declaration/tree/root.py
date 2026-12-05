"""NodeRoot: the node above the groups that start every path (`isa`, `elf`, `c`). It adds no name to a path."""

from bedrock.declaration.tree.node import Node


class NodeRoot(Node):
    def __init__(self) -> None:
        super().__init__("", None)

    def _add_name_to(self, declaration_parts: list[str], inner_names: list[str]) -> None:
        pass
