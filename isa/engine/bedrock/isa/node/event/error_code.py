"""`error_code.yaml` under `event/error_codes/` as a node: a shared error code."""

from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Self

from bedrock.isa.declaration.event.error_code import ProcessorEventErrorCodeDeclaration
from bedrock.isa.node.bit_layout import NodeBitLayout
from bedrock.node.main import Node
from bedrock.node.reference import NodeReference


@dataclass(frozen=True, slots=True, kw_only=True)
class ProcessorEventErrorCodeNode(Node):
    """An error code that events refer to."""

    declaration: ProcessorEventErrorCodeDeclaration

    @property
    def references(self) -> Iterator[NodeReference]:
        return NodeBitLayout(self.declaration.layout).references

    @classmethod
    def of(
        cls, declaration: ProcessorEventErrorCodeDeclaration, name: str, directory: Path, module: Path | None
    ) -> Self:
        """The node of `declaration`, read at `directory`."""
        return cls(name=name, directory=directory, module=module, declaration=declaration)
