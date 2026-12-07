"""`trigger_slot.yaml` as a node: the words of a debug trigger slot."""

from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Self

from bedrock.isa.declaration.trigger_slot import TriggerSlotDeclaration
from bedrock.isa.node.bit_layout import NodeBitLayout
from bedrock.node.main import Node
from bedrock.node.reference import NodeReference


@dataclass(frozen=True, slots=True, kw_only=True)
class TriggerSlotNode(Node):
    """The words of a trigger slot, whose layouts may refer to register formats."""

    declaration: TriggerSlotDeclaration

    @property
    def references(self) -> Iterator[NodeReference]:
        for word in self.declaration.words:
            if word.layout is not None:
                yield from NodeBitLayout(word.layout).references

    @classmethod
    def of(cls, declaration: TriggerSlotDeclaration, name: str, directory: Path, module: Path | None) -> Self:
        """The node of `declaration`, read at `directory`."""
        return cls(name=name, directory=directory, module=module, declaration=declaration)
