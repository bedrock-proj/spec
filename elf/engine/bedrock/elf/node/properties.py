"""`properties.yaml` as a node: the program properties and their bits."""

from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Self

from bedrock.declaration.main import Declaration
from bedrock.elf.declaration.properties import ProgramPropertiesDeclaration
from bedrock.isa.declaration.size.operand import GenericOperandSizeDeclaration
from bedrock.isa.node.extension import ExtensionNode
from bedrock.node.main import Node
from bedrock.node.reference import NodeReference

if TYPE_CHECKING:
    from bedrock.node.tree import SpecificationTree


@dataclass(frozen=True, slots=True, kw_only=True)
class ProgramPropertiesNode(Node):
    """The program properties: `#<property>` is a property, `#<property>.<bit>` one of its bits. `data` names the size
    of a property's data, and a bit may name the extension it stands for."""

    declaration: ProgramPropertiesDeclaration

    def find_member(self, names: Sequence[str], tree: "SpecificationTree") -> Declaration | None:
        properties = [property_ for property_ in self.declaration.properties if property_.name == names[0]]
        if not properties or len(names) > 2:
            return None
        if len(names) == 1:
            return properties[0]
        bits = [bit for bit in properties[0].bits if bit.name == names[1]]
        return bits[0] if bits else None

    @property
    def references(self) -> Iterator[NodeReference]:
        yield NodeReference(self.declaration.data, members=(GenericOperandSizeDeclaration,))
        for property_ in self.declaration.properties:
            for bit in property_.bits:
                if bit.extension is not None:
                    yield NodeReference(bit.extension, nodes=(ExtensionNode,))

    @classmethod
    def of(cls, declaration: ProgramPropertiesDeclaration, name: str, directory: Path, module: Path | None) -> Self:
        """The node of `declaration`, read at `directory`."""
        return cls(name=name, directory=directory, module=module, declaration=declaration)
