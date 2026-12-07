"""`state_record.yaml` as a node: a state record and its slots, expanded to one slot for each register."""

from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Self

from bedrock.declaration.layout.field.main import GenericBitLayoutFieldDeclaration
from bedrock.declaration.list_collection import repeated_items
from bedrock.declaration.reference import SpecificationReferenceDeclaration
from bedrock.isa.declaration.state_record.main import StateRecordDeclaration
from bedrock.isa.declaration.state_record.slot.registers import StateRecordRegistersSlotDeclaration
from bedrock.isa.node.bit_layout import NodeBitLayout
from bedrock.isa.node.register.group import RegisterGroupNode
from bedrock.isa.node.register.main import RegisterNode
from bedrock.node.failure import NodeFailure
from bedrock.node.main import Node
from bedrock.node.reference import NodeReference

if TYPE_CHECKING:
    from bedrock.node.tree import SpecificationTree


@dataclass(frozen=True, slots=True, kw_only=True)
class StateRecordNode(Node):
    """A state record: a slot for a set of registers is one slot for each register, named for it (D13)."""

    declaration: StateRecordDeclaration

    def expand_slots(self, tree: "SpecificationTree") -> tuple[list[str], list[str]]:
        """The names of the slots in order, each register slot expanded, and the names a member set names that its
        group lacks, as the module of this record sees the group."""
        names: list[str] = []
        missing: list[str] = []
        for slot in self.declaration.slots:
            if not isinstance(slot, StateRecordRegistersSlotDeclaration):
                names.append(slot.name)
            elif isinstance(slot.registers, SpecificationReferenceDeclaration):
                names.append(tree.resolve(slot.registers, RegisterNode).name)
            else:
                group = tree.resolve(slot.registers.collection, RegisterGroupNode)
                chosen, absent = group.expand(slot.registers.members, tree.find_scope(self.module))
                names.extend(chosen)
                missing.extend(absent)
        return names, missing

    @property
    def references(self) -> Iterator[NodeReference]:
        for slot in self.declaration.slots:
            if not isinstance(slot, StateRecordRegistersSlotDeclaration):
                yield from NodeBitLayout(slot.layout).references
            elif isinstance(slot.registers, SpecificationReferenceDeclaration):
                yield NodeReference(slot.registers, nodes=(RegisterNode,))
            else:
                yield NodeReference(slot.registers.collection, nodes=(RegisterGroupNode,))

    def check(self, tree: "SpecificationTree") -> Iterator[NodeFailure]:
        """A member set names registers of its group; no two slots share a name once expanded; a presence field's
        `slots` names expanded slots, a range running in slot order (D13)."""
        path = self.make_file(self.declaration).path
        names, missing = self.expand_slots(tree)
        if missing:
            yield NodeFailure(path, "member_unresolved", f"register sets name registers their groups lack: {missing}")
        repeated = repeated_items(names)
        if repeated:
            yield NodeFailure(path, "slot_repeated", f"slot names written twice once expanded: {repeated}")
        for slot in self.declaration.slots:
            if isinstance(slot, StateRecordRegistersSlotDeclaration):
                continue
            for field in NodeBitLayout(slot.layout).resolve_pattern(tree).fields:
                if not isinstance(field, GenericBitLayoutFieldDeclaration) or field.slots is None:
                    continue
                if isinstance(field.slots, str):
                    ends = [field.slots]
                else:
                    ends = [field.slots.start] if field.slots.end is None else [field.slots.start, field.slots.end]
                absent = [end for end in ends if end not in names]
                if absent:
                    yield NodeFailure(path, "slot_unresolved", f"field {field.name} names no slot {absent}")
                elif len(ends) == 2 and names.index(ends[1]) < names.index(ends[0]):
                    yield NodeFailure(path, "slot_unresolved", f"field {field.name} names slots that run backwards")

    @classmethod
    def of(cls, declaration: StateRecordDeclaration, name: str, directory: Path, module: Path | None) -> Self:
        """The node of `declaration`, read at `directory`."""
        return cls(name=name, directory=directory, module=module, declaration=declaration)
