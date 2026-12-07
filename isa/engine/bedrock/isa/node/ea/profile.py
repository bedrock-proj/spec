"""`profile.yaml` as a node: an effective-address profile and its forms."""

from collections.abc import Iterator, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Self

from bedrock.isa.declaration.ea.form.collection import GenericEaFormCollectionDeclaration
from bedrock.isa.declaration.ea.form.main import GenericEaFormDeclaration
from bedrock.isa.declaration.ea.profile import GenericEaProfileDeclaration
from bedrock.isa.node.ea.form.main import EaFormNode
from bedrock.isa.node.event.main import ProcessorEventNode
from bedrock.node.file import NodeFile
from bedrock.node.item_collection import ItemCollectionNode
from bedrock.node.main import Node
from bedrock.node.reference import NodeReference

type _Profile = GenericEaProfileDeclaration[GenericEaFormCollectionDeclaration[GenericEaFormDeclaration[object]]]


@dataclass(frozen=True, slots=True, kw_only=True)
class EaProfileNode(Node):
    """An EA profile: its forms, listed beside it, are its children."""

    declaration: _Profile
    forms: Mapping[str, EaFormNode]

    @property
    def children(self) -> Mapping[str, Node]:
        return self.forms

    @property
    def files(self) -> Iterator[NodeFile]:
        yield self.make_file(self.declaration)
        yield self.make_file(self.declaration.forms)

    @property
    def references(self) -> Iterator[NodeReference]:
        yield NodeReference(self.declaration.default_event, nodes=(ProcessorEventNode,))

    @classmethod
    def of(cls, declaration: _Profile, name: str, directory: Path, module: Path | None) -> Self:
        """The node of `declaration`, read at `directory`."""
        forms = ItemCollectionNode.build_items(declaration.forms, directory, module, EaFormNode.of)
        return cls(name=name, directory=directory, module=module, declaration=declaration, forms=forms)
