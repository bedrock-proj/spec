"""`tls.yaml` as a node: the thread-local storage models."""

from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Self

from bedrock.elf.declaration.tls import TlsDeclaration
from bedrock.elf.node.relocation.main import RelocationNode
from bedrock.node.main import Node
from bedrock.node.reference import NodeReference


@dataclass(frozen=True, slots=True, kw_only=True)
class TlsNode(Node):
    """The TLS models: each relocation a model lists is a relocation node."""

    declaration: TlsDeclaration

    @property
    def references(self) -> Iterator[NodeReference]:
        for model in self.declaration.models:
            for relocation in model.relocations:
                yield NodeReference(relocation, nodes=(RelocationNode,))

    @classmethod
    def of(cls, declaration: TlsDeclaration, name: str, directory: Path, module: Path | None) -> Self:
        """The node of `declaration`, read at `directory`."""
        return cls(name=name, directory=directory, module=module, declaration=declaration)
