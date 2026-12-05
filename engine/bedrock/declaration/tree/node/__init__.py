"""Node of the declaration tree. A node knows its name and its parent; its path follows from where it sits."""

import pathlib
from collections.abc import Iterator
from typing import ClassVar, Protocol, Self

from bedrock.declaration.path import Path


class Placeable(Protocol):
    """A node class that sits in a directory and adds itself under `parent` when the directory declares it."""

    def load_into(self, directory: pathlib.Path, parent: "Node", base: "Node | None") -> object:
        """`base` is the node at the place of `parent` in the declarations that `directory` adds to, or `None`."""
        ...


class Node:
    inner: ClassVar[bool] = False
    """Whether a path names this node after `#`."""
    contents: ClassVar[tuple[Placeable, ...]] = ()
    """The node classes that this class adds to those of its base classes for this node's directory."""

    def __init__(self, name: str, parent: "Node | None") -> None:
        self.name = name
        self.parent = parent
        self._children: dict[str, Node] = {}
        if parent is not None:
            parent._adopt(self)

    @property
    def children(self) -> tuple["Node", ...]:
        return tuple(self._children.values())

    def compute_path(self) -> Path:
        declaration_parts: list[str] = []
        inner_names: list[str] = []
        node: Node | None = self
        while node is not None:
            node._add_name_to(declaration_parts, inner_names)
            node = node.parent
        return Path(tuple(reversed(declaration_parts)), tuple(reversed(inner_names)))

    @classmethod
    def get_or_create(cls, name: str, parent: "Node | None") -> Self:
        """The child of `parent` named `name` if it is of this class, or a new one."""
        existing = parent.get_child(name) if parent is not None else None
        return existing if isinstance(existing, cls) else cls(name, parent)

    def get_child(self, name: str) -> "Node | None":
        return self._children.get(name)

    def find_child(self, name: str, *, inner: bool) -> "Node":
        found = [
            named
            for child in self._children.values()
            for named in child._list_named_nodes()
            if named.name == name and named.inner == inner
        ]
        if len(found) != 1:
            raise LookupError(f"{self.compute_path()} has {len(found)} children named {name!r}")
        return found[0]

    def load_contents(self, directory: pathlib.Path, base: "Node | None") -> None:
        """Add what `directory` declares for `list_contents()`. `base` is this node's place in what it adds to."""
        for node_class in self.list_contents():
            node_class.load_into(directory, self, base)

    @classmethod
    def list_contents(cls) -> tuple[Placeable, ...]:
        """The node classes that may sit in this node's directory: the `contents` of each class, base classes first."""
        return tuple(node_class for owner in reversed(cls.__mro__) for node_class in vars(owner).get("contents", ()))

    def _add_name_to(self, declaration_parts: list[str], inner_names: list[str]) -> None:
        (inner_names if self.inner else declaration_parts).append(self.name)

    def _list_named_nodes(self) -> Iterator["Node"]:
        """The nodes that a path names in place of this node."""
        yield self

    def _adopt(self, child: "Node") -> None:
        if child.name in self._children:
            raise ValueError(f"{child.name!r} appears twice under {self.compute_path()}")
        self._children[child.name] = child
