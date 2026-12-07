"""`isa/extensions/CFI/` as a node: what CFI adds there."""

from collections.abc import Iterator, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Self

from bedrock.cfi.declaration.module import ModuleDeclaration
from bedrock.cfi.node.landing import ControlTransferLandingNode
from bedrock.isa.node.control_register_augmentation import ControlRegisterAugmentation
from bedrock.isa.node.event.class_augmentation import ProcessorEventClassAugmentation
from bedrock.isa.node.event.frame.augmentation import ProcessorEventFrameAugmentation
from bedrock.isa.node.extension_addition import ExtensionAdditionNode
from bedrock.isa.node.instruction.main import InstructionNode
from bedrock.isa.node.register.extension_directory import RegisterExtensionDirectoryNode
from bedrock.isa.node.stack_record.main import StackRecordNode
from bedrock.isa.node.state_record.main import StateRecordNode
from bedrock.node.file import NodeFile
from bedrock.node.item_collection import ItemCollectionNode
from bedrock.node.main import Node


@dataclass(frozen=True, slots=True, kw_only=True)
class ModuleNode(ExtensionAdditionNode):
    """What CFI adds: `landing`, its stack and state records, its instructions and register groups. Its control
    register fragments, its frame fragment and its event class directories are augmentations of base items."""

    declaration: ModuleDeclaration
    landing: ControlTransferLandingNode
    stack_records: ItemCollectionNode[StackRecordNode]
    state_records: ItemCollectionNode[StateRecordNode]

    @property
    def children(self) -> Mapping[str, Node]:
        return {
            **super(ModuleNode, self).children,
            "landing": self.landing,
            "stack_records": self.stack_records,
            "state_records": self.state_records,
        }

    @property
    def files(self) -> Iterator[NodeFile]:
        # The list files of the base items CFI adds to are CFI's own; the items' files go with the base items.
        yield self.make_file(self.declaration)
        yield self.make_file(self.declaration.control_registers, self.directory / "control_registers")
        yield self.make_file(self.declaration.event, self.directory / "event")
        yield self.make_file(self.declaration.event.classes, self.directory / "event")

    @classmethod
    def of(cls, declaration: ModuleDeclaration, name: str, directory: Path) -> Self:
        """The node of what CFI, the extension `name`, adds, read at `directory`."""
        controls = directory / "control_registers"
        event = directory / "event"
        registers, group_augmentations = RegisterExtensionDirectoryNode.of(
            declaration.registers, declaration.registers.groups, None, "registers", directory / "registers", directory
        )
        frame = NodeFile(declaration.event.frame, event, directory)
        return cls(
            name=name,
            directory=directory,
            module=directory,
            declaration=declaration,
            instructions=ItemCollectionNode.of(
                declaration.instructions, "instructions", directory / "instructions", directory, InstructionNode.of
            ),
            registers=registers,
            register_group_augmentations=group_augmentations,
            event_class_augmentations=ProcessorEventClassAugmentation.of_classes(
                declaration.event.classes, event, directory
            ),
            control_register_augmentations=tuple(
                ControlRegisterAugmentation(item.augments, item.layout, NodeFile(item, controls / item_name, directory))
                for item_name, item in declaration.control_registers.items.items()
            ),
            frame_augmentations=tuple(
                ProcessorEventFrameAugmentation(slot.augments, slot.layout, frame)
                for slot in declaration.event.frame.slots
            ),
            landing=ControlTransferLandingNode.of(declaration.landing, "landing", directory, directory),
            stack_records=ItemCollectionNode.of(
                declaration.stack_records, "stack_records", directory / "stack_records", directory, StackRecordNode.of
            ),
            state_records=ItemCollectionNode.of(
                declaration.state_records, "state_records", directory / "state_records", directory, StateRecordNode.of
            ),
        )
