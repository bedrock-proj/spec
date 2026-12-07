"""`code_model.yaml` under `code_models/` as a node: a code model and its relocations."""

from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Self

from bedrock.elf.declaration.code_model import CodeModelDeclaration
from bedrock.elf.node.relocation.main import RelocationNode
from bedrock.node.main import Node
from bedrock.node.reference import NodeReference


@dataclass(frozen=True, slots=True, kw_only=True)
class CodeModelNode(Node):
    """A code model: each of its relocations is a relocation node."""

    declaration: CodeModelDeclaration

    @property
    def references(self) -> Iterator[NodeReference]:
        for relocation in self.declaration.relocations:
            yield NodeReference(relocation, nodes=(RelocationNode,))

    @classmethod
    def of(cls, declaration: CodeModelDeclaration, name: str, directory: Path, module: Path | None) -> Self:
        """The node of `declaration`, read at `directory`."""
        return cls(name=name, directory=directory, module=module, declaration=declaration)
