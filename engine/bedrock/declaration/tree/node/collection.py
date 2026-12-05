"""CollectionNode: a directory that only lists elements, such as `isa/instructions/`."""

import pathlib
from collections.abc import Iterator
from typing import ClassVar

from bedrock.declaration.tree.node import Node
from bedrock.declaration.tree.node.element_list import ElementListMixin


class CollectionNode(ElementListMixin):
    directory_name: ClassVar[str]
    addressed: ClassVar[bool]
    """Whether a path names the collection. Unless it does, a path names the elements directly."""

    @classmethod
    def load_into(cls, directory: pathlib.Path, parent: Node, base: Node | None) -> None:
        """Add the collection at `directory/<directory_name>` if it has a list, with its elements."""
        folder = directory / cls.directory_name
        if cls.find_list(folder) is None:
            return
        collection = cls.get_or_create(cls.directory_name, parent)
        collection.load_contents(folder, base.get_child(cls.directory_name) if base is not None else None)

    def _add_name_to(self, declaration_parts: list[str], inner_names: list[str]) -> None:
        if self.addressed:
            super()._add_name_to(declaration_parts, inner_names)

    def _list_named_nodes(self) -> Iterator[Node]:
        if self.addressed:
            yield self
        else:
            for child in self.children:
                yield from child._list_named_nodes()
