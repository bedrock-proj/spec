"""A directory whose list file names its items, each a directory of its own."""

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Generic, TypeVar

from bedrock.declaration.directory import DirectoryDeclaration
from bedrock.declaration.item_collection import GenericItemCollectionDeclaration
from bedrock.node.main import Node

ItemT = TypeVar("ItemT", bound=Node, covariant=True)


@dataclass(frozen=True, slots=True, kw_only=True)
class ItemCollectionNode(Node, Generic[ItemT]):  # noqa: UP046
    """The directory of a list file: each listed name is a child, in order."""

    declaration: GenericItemCollectionDeclaration[DirectoryDeclaration]
    items: Mapping[str, ItemT]

    @property
    def children(self) -> Mapping[str, Node]:
        return self.items

    @staticmethod
    def of[DeclarationT: DirectoryDeclaration, NodeT: Node](
        declaration: GenericItemCollectionDeclaration[DeclarationT],
        name: str,
        directory: Path,
        module: Path | None,
        item: Callable[[DeclarationT, str, Path, Path | None], NodeT],
    ) -> "ItemCollectionNode[NodeT]":
        """The node of `declaration` at `directory`, each item made by `item` at the directory of its name."""
        return ItemCollectionNode(
            name=name,
            directory=directory,
            module=module,
            declaration=declaration,
            items=ItemCollectionNode.build_items(declaration, directory, module, item),
        )

    @staticmethod
    def build_items[DeclarationT: DirectoryDeclaration, NodeT: Node](
        declaration: GenericItemCollectionDeclaration[DeclarationT],
        directory: Path,
        module: Path | None,
        item: Callable[[DeclarationT, str, Path, Path | None], NodeT],
    ) -> Mapping[str, NodeT]:
        """The items of a list file read at `directory`, each made by `item` at the directory of its name. A node
        whose list file is one of its own files, with the items as its children, makes them with this."""
        return {name: item(value, name, directory / name, module) for name, value in declaration.items.items()}
