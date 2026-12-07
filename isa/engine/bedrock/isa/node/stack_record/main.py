"""`stack_record.yaml` as a node: a stack record and its slots."""

from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Self

from bedrock.declaration.list_collection import repeated_items
from bedrock.isa.declaration.stack_record.main import StackRecordDeclaration
from bedrock.isa.declaration.stack_record.slot.register import StackRecordRegisterSlotDeclaration
from bedrock.isa.node.register.main import RegisterNode
from bedrock.node.failure import NodeFailure
from bedrock.node.main import Node
from bedrock.node.reference import NodeReference

if TYPE_CHECKING:
    from bedrock.node.tree import SpecificationTree


@dataclass(frozen=True, slots=True, kw_only=True)
class StackRecordNode(Node):
    """A stack record: a slot that saves a register takes the register's name (D13)."""

    declaration: StackRecordDeclaration

    def expand_slots(self, tree: "SpecificationTree") -> list[str]:
        """The names of the slots in order: a register slot's is its register's name."""
        return [
            tree.resolve(slot.register_, RegisterNode).name
            if isinstance(slot, StackRecordRegisterSlotDeclaration)
            else slot.name
            for slot in self.declaration.slots
        ]

    @property
    def references(self) -> Iterator[NodeReference]:
        for slot in self.declaration.slots:
            if isinstance(slot, StackRecordRegisterSlotDeclaration):
                yield NodeReference(slot.register_, nodes=(RegisterNode,))

    def check(self, tree: "SpecificationTree") -> Iterator[NodeFailure]:
        """No two slots share a name (D13)."""
        repeated = repeated_items(self.expand_slots(tree))
        if repeated:
            yield NodeFailure(
                self.make_file(self.declaration).path, "slot_repeated", f"slot names written twice: {repeated}"
            )

    @classmethod
    def of(cls, declaration: StackRecordDeclaration, name: str, directory: Path, module: Path | None) -> Self:
        """The node of `declaration`, read at `directory`."""
        return cls(name=name, directory=directory, module=module, declaration=declaration)
