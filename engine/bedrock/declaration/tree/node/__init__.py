"""Node of the declaration tree. A node knows its name and its parent; its path follows from where it sits."""

import dataclasses
from collections.abc import Iterator
from typing import ClassVar, Protocol, Self

from bedrock.declaration.error import NotFound
from bedrock.declaration.path import Path
from bedrock.declaration.tree.placement import Placement


class Placeable(Protocol):
    """A node class that sits in a directory and adds itself under `parent` when the directory declares it."""

    def load_into(self, placement: Placement, parent: "Node") -> None:
        """Add what `placement.directory` declares for this class under `parent`."""
        ...


class Node:
    inner: ClassVar[bool] = False
    """Whether a path names this node after `#`."""
    contents: ClassVar[tuple[Placeable, ...]] = ()
    """The node classes that this class adds to those of its base classes for this node's directory."""

    owns_contents: ClassVar[bool] = False
    """Whether this node is the owner of the nodes made below it, such as an extension."""

    def __init__(self, name: str, parent: "Node | None", *, owner: "Node | None" = None) -> None:
        self.name = name
        self.parent = parent
        self.owner: Node
        """The node that placed this one: itself if it owns its contents or sits at the top, or else as given."""
        if self.owns_contents or parent is None:
            self.owner = self
        else:
            self.owner = owner if owner is not None else parent.owner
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

    def walk(self) -> Iterator["Node"]:
        """This node, then each node below it, parents first."""
        yield self
        for child in self._children.values():
            yield from child.walk()

    def find_node(self, path: Path) -> "Node":
        """The node that `path` names, counted from this node."""
        node = self
        for part in path.declaration_parts:
            node = node.find_child(part, inner=False)
        for name in path.inner_names:
            node = node.find_child(name, inner=True)
        return node

    @classmethod
    def get_or_create(cls, name: str, parent: "Node", *, owner: "Node") -> Self:
        """The child of `parent` named `name` if it is of this class, or a new one that `owner` places."""
        existing = parent.get_child(name)
        return existing if isinstance(existing, cls) else cls(name, parent, owner=owner)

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
            raise NotFound(f"{str(self.compute_path()) or 'the root'} has {len(found)} children named {name!r}")
        return found[0]

    def load_contents(self, placement: Placement) -> None:
        """Add what `placement.directory` declares for `list_contents()`. `placement.base` is this node's place in
        what it adds to."""
        placement = self.place_contents(placement)
        for node_class in self.list_contents():
            node_class.load_into(placement, self)

    def place_contents(self, placement: Placement) -> Placement:
        """The placement of what this node holds: a node that owns its contents is their owner."""
        return dataclasses.replace(placement, owner=self) if self.owns_contents else placement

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
