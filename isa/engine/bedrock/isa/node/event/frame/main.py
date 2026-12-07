"""`frame.yaml` under `event/` as a node: the event frame, with the fields extensions add to its slots."""

from collections.abc import Iterator, Mapping, Sequence
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import TYPE_CHECKING, Self

from bedrock.declaration.layout.main import BitLayoutDeclaration, GenericBitLayoutPatternDeclaration
from bedrock.declaration.main import Declaration
from bedrock.isa.declaration.event.frame.field import ProcessorEventFrameBitLayoutFieldDeclaration
from bedrock.isa.declaration.event.frame.main import ProcessorEventFrameDeclaration
from bedrock.isa.declaration.event.frame.slot.layout import ProcessorEventFrameLayoutSlotDeclaration
from bedrock.isa.node.bit_layout import NodeBitLayout
from bedrock.isa.node.event.frame.augmentation import ProcessorEventFrameAugmentation
from bedrock.isa.node.register.main import RegisterNode
from bedrock.node.file import NodeFile
from bedrock.node.layout_join import join_bit_layouts
from bedrock.node.main import Node
from bedrock.node.reference import NodeReference

if TYPE_CHECKING:
    from bedrock.node.tree import SpecificationTree


@dataclass(frozen=True, slots=True, kw_only=True)
class ProcessorEventFrameNode(Node):
    """The event frame and the fragments extensions add to its slots, by the name of the slot each one's `augments`
    names, in module order. `#<slot>` is a slot or a payload slot, and `#<slot>.<field>` a field of a slot's joined
    layout."""

    declaration: ProcessorEventFrameDeclaration
    augmentations: Mapping[str, tuple[ProcessorEventFrameAugmentation, ...]] = field(
        default_factory=dict[str, tuple[ProcessorEventFrameAugmentation, ...]]
    )

    def join_slot_layout(self, name: str) -> BitLayoutDeclaration[ProcessorEventFrameBitLayoutFieldDeclaration] | None:
        """The layout of the slot `name` with the fields of every fragment of it, or `None` for no layout slot of that
        name. Raise `ValueError` when a fragment does not join, as `ControlRegisterNode.join_layout` does."""
        slots = [
            slot
            for slot in self.declaration.slots
            if isinstance(slot, ProcessorEventFrameLayoutSlotDeclaration) and slot.name == name
        ]
        if not slots:
            return None
        layout = slots[0].layout
        for augmentation in self.augmentations.get(name, ()):
            fragment = augmentation.layout
            if not isinstance(layout, GenericBitLayoutPatternDeclaration):
                raise ValueError(f"a fragment adds fields to slot {name}, whose layout is not written in place")
            if not isinstance(fragment, GenericBitLayoutPatternDeclaration):
                raise ValueError("a fragment's layout is written in place")
            layout = join_bit_layouts(layout, fragment)
        return layout

    def augment(self, augmentations: Mapping[str, Sequence[ProcessorEventFrameAugmentation]]) -> Self:
        """This frame with `augmentations`, by the name of the slot they add to, after its own."""
        joined = dict(self.augmentations)
        for name, slot_augmentations in augmentations.items():
            joined[name] = (*joined.get(name, ()), *slot_augmentations)
        return replace(self, augmentations=joined)

    def find_member(self, names: Sequence[str], tree: "SpecificationTree") -> Declaration | None:
        slots = [slot for slot in self.declaration.slots if slot.name == names[0]]
        payload_slots = [slot for slot in self.declaration.payload_slots if slot.name == names[0]]
        if len(names) == 1:
            return slots[0] if slots else payload_slots[0] if payload_slots else None
        layout = self.join_slot_layout(names[0])
        return None if layout is None else NodeBitLayout(layout).find_member(names[1:], tree)

    @property
    def files(self) -> Iterator[NodeFile]:
        yield self.make_file(self.declaration)
        for slot_augmentations in self.augmentations.values():
            for augmentation in slot_augmentations:
                yield augmentation.file

    @property
    def references(self) -> Iterator[NodeReference]:
        for slot in self.declaration.slots:
            if isinstance(slot, ProcessorEventFrameLayoutSlotDeclaration):
                yield from NodeBitLayout(slot.layout).references
            else:
                yield NodeReference(slot.register_, nodes=(RegisterNode,))
        for slot_augmentations in self.augmentations.values():
            for augmentation in slot_augmentations:
                yield from NodeBitLayout(augmentation.layout).references

    @classmethod
    def of(cls, declaration: ProcessorEventFrameDeclaration, name: str, directory: Path, module: Path | None) -> Self:
        """The node of `declaration`, read at `directory`, with no fragments."""
        return cls(name=name, directory=directory, module=module, declaration=declaration)
