"""`tlsdesc.yaml` as a node: the TLS descriptor and its code sequences."""

from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Self

from bedrock.elf.declaration.tlsdesc import TlsDescriptorDeclaration
from bedrock.elf.node.relocation.main import RelocationNode
from bedrock.node.main import Node
from bedrock.node.reference import NodeReference


@dataclass(frozen=True, slots=True, kw_only=True)
class TlsDescriptorNode(Node):
    """The TLS descriptor: the call of each code sequence names a relocation node."""

    declaration: TlsDescriptorDeclaration

    @property
    def references(self) -> Iterator[NodeReference]:
        for sequence in self.declaration.sequences:
            yield NodeReference(sequence.call.relocation, nodes=(RelocationNode,))

    @classmethod
    def of(cls, declaration: TlsDescriptorDeclaration, name: str, directory: Path, module: Path | None) -> Self:
        """The node of `declaration`, read at `directory`."""
        return cls(name=name, directory=directory, module=module, declaration=declaration)
