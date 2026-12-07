"""An extension as a node: its item in the base module's list, joined to what it adds in its directory."""

from collections.abc import Iterator, Mapping, Sequence
from dataclasses import dataclass
from typing import TYPE_CHECKING

from bedrock.declaration.main import Declaration
from bedrock.isa.declaration.extension import ExtensionDeclaration
from bedrock.isa.node.extension_addition import ExtensionAdditionNode
from bedrock.node.failure import NodeFailure
from bedrock.node.file import NodeFile
from bedrock.node.main import Node
from bedrock.node.reference import NodeReference

if TYPE_CHECKING:
    from bedrock.node.tree import SpecificationTree


@dataclass(slots=True, kw_only=True)
class ExtensionNode(Node[ExtensionDeclaration]):
    """`isa/extensions/<X>`: `declaration` is the extension's `extension.yaml`, read from the base module's list, and
    `addition` what the extension adds in its directory, whose children are this node's."""

    addition: ExtensionAdditionNode

    @property
    def children(self) -> Mapping[str, Node]:
        return self.addition.children

    def find_member(self, names: Sequence[str], tree: "SpecificationTree") -> Declaration | None:
        return self.addition.find_member(names, tree)

    @property
    def files(self) -> Iterator[NodeFile]:
        yield self.make_file(self.declaration)
        yield from self.addition.files

    @property
    def references(self) -> Iterator[NodeReference]:
        for depended in self.declaration.depends:
            yield NodeReference(depended, nodes=(ExtensionNode,))
        yield from self.addition.references

    def check(self, tree: "SpecificationTree") -> Iterator[NodeFailure]:
        return self.addition.check(tree)

    def freeze(self) -> None:
        # The addition is no node of the walk; its children are, through this node.
        super(ExtensionNode, self).freeze()
        self.addition.freeze()
