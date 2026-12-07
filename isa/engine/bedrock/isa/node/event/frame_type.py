"""`frame_type.yaml` as a node: a frame type and the payload slots it fills."""

from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Self

from bedrock.isa.declaration.event.frame.payload_slot import ProcessorEventFramePayloadSlotDeclaration
from bedrock.isa.declaration.event.frame_type import ProcessorEventFrameTypeDeclaration
from bedrock.node.main import Node
from bedrock.node.reference import NodeReference


@dataclass(frozen=True, slots=True, kw_only=True)
class ProcessorEventFrameTypeNode(Node):
    """A frame type: each of its payload slots is a payload slot of the frame."""

    declaration: ProcessorEventFrameTypeDeclaration

    @property
    def references(self) -> Iterator[NodeReference]:
        for slot in self.declaration.payload_slots:
            yield NodeReference(slot, members=(ProcessorEventFramePayloadSlotDeclaration,))

    @classmethod
    def of(
        cls, declaration: ProcessorEventFrameTypeDeclaration, name: str, directory: Path, module: Path | None
    ) -> Self:
        """The node of `declaration`, read at `directory`."""
        return cls(name=name, directory=directory, module=module, declaration=declaration)
