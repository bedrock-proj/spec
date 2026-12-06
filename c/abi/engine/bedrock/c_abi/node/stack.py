"""`stack.yaml` as a node: the stack of a call."""

from dataclasses import dataclass
from pathlib import Path
from typing import Self

from bedrock.c_abi.declaration.stack import CallStackDeclaration
from bedrock.node.main import Node


@dataclass(frozen=True, slots=True, kw_only=True)
class CallStackNode(Node):
    """The stack of a call, with no reference to other files."""

    declaration: CallStackDeclaration

    @classmethod
    def of(cls, declaration: CallStackDeclaration, name: str, directory: Path, module: Path | None) -> Self:
        """The node of `declaration`, read at `directory`."""
        return cls(name=name, directory=directory, module=module, declaration=declaration)
