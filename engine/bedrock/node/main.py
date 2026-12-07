"""A node of the specification tree: a directory or a file that a reference path names."""

from collections.abc import Iterator, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING, Generic, TypeVar

from bedrock.declaration.directory import DirectoryDeclaration
from bedrock.declaration.main import Declaration
from bedrock.node.failure import NodeFailure
from bedrock.node.file import NodeFile
from bedrock.node.reference import NodeReference

# The tree resolves references among nodes; this module names it only in annotations.
if TYPE_CHECKING:
    from bedrock.node.tree import SpecificationTree

# Covariant, so that a node of any kind is a `Node`: no node code sets `declaration`, and a frozen node refuses it.
DeclarationT = TypeVar("DeclarationT", bound=DirectoryDeclaration, covariant=True, default=DirectoryDeclaration)


# Nodes are made children first. Joining the extensions makes new nodes and puts them in their parents' places; then
# `freeze` stops every change. A child's place in its parent's mapping is its path part.
@dataclass(slots=True, kw_only=True)
class Node(Generic[DeclarationT]):  # noqa: UP046
    """A node made from the declaration read at `directory`. `name` is its part of a reference path: an item's name
    from its list, or a literal its parent's class writes. `module` is the directory of the extension that owns it, or
    `None` for the base module and the ABIs.

    Each kind of node is a subclass that gives the type of its `declaration`, names its children, and states the
    references at its places with the kinds they take.
    """

    # First, so that it is set before any field a frozen node would refuse.
    _frozen: bool = field(default=False, init=False, repr=False, compare=False)
    name: str
    directory: Path
    module: Path | None
    declaration: DeclarationT

    def __setattr__(self, name: str, value: object) -> None:
        # A frozen node refuses every change; until then a field is set as in any dataclass.
        try:
            frozen = self._frozen
        except AttributeError:
            frozen = False
        if frozen:
            raise AttributeError("a frozen node does not change")
        object.__setattr__(self, name, value)

    def freeze(self) -> None:
        """Stop every change to this node, once the tree it is in is joined."""
        self._frozen = True

    @property
    def children(self) -> Mapping[str, "Node"]:
        """The children by their path parts, in order."""
        return {}

    def is_seen_from(self, scope: frozenset[Path] | None) -> bool:
        """Whether this node is seen from a module whose scope is `scope`, or from everywhere when `scope` is `None`. A
        node of the base module or an ABI is seen from everywhere, an extension's node from the modules that see it."""
        return self.module is None or scope is None or self.module in scope

    def find_child(self, name: str) -> "Node | None":
        """The child whose path part is `name`, if any."""
        return self.children.get(name)

    def find_member(self, names: Sequence[str], tree: "SpecificationTree") -> Declaration | None:
        """The record that `#<names>` names in this node, if any. `tree` resolves a layout that refers to a register
        format."""
        return None

    def make_file(self, declaration: DirectoryDeclaration, directory: Path | None = None) -> NodeFile:
        """`declaration`, read at `directory` or this node's directory, as a file of this node's module."""
        return NodeFile(declaration, self.directory if directory is None else directory, self.module)

    @property
    def files(self) -> Iterator[NodeFile]:
        """The declaration files this node holds: its own, and the files below it that are no node of their own (a
        list file whose items are children, the node's own record, what an extension adds to it)."""
        yield self.make_file(self.declaration)

    @property
    def references(self) -> Iterator[NodeReference]:
        """The references written in the files this node holds, each with the kinds its place takes."""
        return iter(())

    def check(self, tree: "SpecificationTree") -> Iterator[NodeFailure]:
        """The failures of the checks that look into other files, once every reference resolves."""
        return iter(())
