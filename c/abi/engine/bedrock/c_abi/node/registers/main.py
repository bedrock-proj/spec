"""`registers/` of the C ABI as a node: the registers of a call."""

from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Self

from bedrock.c_abi.declaration.registers.main import CallRegistersDeclaration
from bedrock.c_abi.node.registers.preservation import RegisterPreservationNode
from bedrock.c_abi.node.registers.return_ import RegisterReturnNode
from bedrock.node.main import Node


@dataclass(frozen=True, slots=True, kw_only=True)
class CallRegistersNode(Node):
    """Which registers a call preserves, and which a value returns in."""

    declaration: CallRegistersDeclaration
    preservation: RegisterPreservationNode
    return_: RegisterReturnNode

    @property
    def children(self) -> Mapping[str, Node]:
        return {"preservation": self.preservation, "return": self.return_}

    @classmethod
    def of(cls, declaration: CallRegistersDeclaration, name: str, directory: Path, module: Path | None) -> Self:
        """The node of `declaration`, read at `directory`."""
        return cls(
            name=name,
            directory=directory,
            module=module,
            declaration=declaration,
            preservation=RegisterPreservationNode.of(declaration.preservation, "preservation", directory, module),
            return_=RegisterReturnNode.of(declaration.return_, "return", directory, module),
        )
