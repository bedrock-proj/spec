"""`event.yaml` as a node: an event, with the error code written beside it."""

from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Self

from bedrock.isa.declaration.event.main import ProcessorEventDeclaration
from bedrock.isa.node.bit_layout import NodeBitLayout
from bedrock.isa.node.event.error_code import ProcessorEventErrorCodeNode
from bedrock.isa.node.event.frame_type import ProcessorEventFrameTypeNode
from bedrock.node.file import NodeFile
from bedrock.node.main import Node
from bedrock.node.reference import NodeReference


@dataclass(frozen=True, slots=True, kw_only=True)
class ProcessorEventNode(Node):
    """An event: its frame type and shared error code are references; its own error code is its own record."""

    declaration: ProcessorEventDeclaration

    @property
    def files(self) -> Iterator[NodeFile]:
        yield self.make_file(self.declaration)
        if self.declaration.own_error_code is not None:
            yield self.make_file(self.declaration.own_error_code)

    @property
    def references(self) -> Iterator[NodeReference]:
        yield NodeReference(self.declaration.frame_type, nodes=(ProcessorEventFrameTypeNode,))
        if self.declaration.error_code is not None:
            yield NodeReference(self.declaration.error_code, nodes=(ProcessorEventErrorCodeNode,))
        if self.declaration.own_error_code is not None:
            yield from NodeBitLayout(self.declaration.own_error_code.layout).references

    @classmethod
    def of(cls, declaration: ProcessorEventDeclaration, name: str, directory: Path, module: Path | None) -> Self:
        """The node of `declaration`, read at `directory`."""
        return cls(name=name, directory=directory, module=module, declaration=declaration)
