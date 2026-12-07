"""`types.yaml` as a node: the C types."""

from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Self

from bedrock.c_abi.declaration.registers.return_ import RegisterReturnClassDeclaration
from bedrock.c_abi.declaration.types import CTypesDeclaration
from bedrock.node.main import Node
from bedrock.node.reference import NodeReference


@dataclass(frozen=True, slots=True, kw_only=True)
class CTypesNode(Node):
    """The C types: each names the class it returns in."""

    declaration: CTypesDeclaration

    @property
    def references(self) -> Iterator[NodeReference]:
        for type_ in self.declaration.types:
            yield NodeReference(type_.return_class, members=(RegisterReturnClassDeclaration,))

    @classmethod
    def of(cls, declaration: CTypesDeclaration, name: str, directory: Path, module: Path | None) -> Self:
        """The node of `declaration`, read at `directory`."""
        return cls(name=name, directory=directory, module=module, declaration=declaration)
