"""`isa/extensions/VECTOR/` as a node: what VECTOR adds there."""

from collections.abc import Iterator, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Self

from bedrock.isa.node.cpuid.index import CpuidIndexNode
from bedrock.isa.node.ea.profile import EaProfileNode
from bedrock.isa.node.event.class_augmentation import ProcessorEventClassAugmentation
from bedrock.isa.node.extension_addition import ExtensionAdditionNode
from bedrock.isa.node.instruction.main import InstructionNode
from bedrock.isa.node.register.extension_directory import RegisterExtensionDirectoryNode
from bedrock.isa.node.state_record.main import StateRecordNode
from bedrock.node.file import NodeFile
from bedrock.node.item_collection import ItemCollectionNode
from bedrock.node.main import Node
from bedrock.vector.declaration.module import ModuleDeclaration
from bedrock.vector.node.size.main import SizeNode


@dataclass(frozen=True, slots=True, kw_only=True)
class ModuleNode(ExtensionAdditionNode):
    """What VECTOR adds: its sizes, CPUID indices, EA profiles, state records, instructions and register groups. Its
    event class directories are augmentations of base event classes."""

    declaration: ModuleDeclaration
    size: SizeNode
    cpuid: ItemCollectionNode[CpuidIndexNode]
    ea: ItemCollectionNode[EaProfileNode]
    state_records: ItemCollectionNode[StateRecordNode]

    @property
    def children(self) -> Mapping[str, Node]:
        return {
            **super(ModuleNode, self).children,
            "size": self.size,
            "cpuid": self.cpuid,
            "ea": self.ea,
            "state_records": self.state_records,
        }

    @property
    def files(self) -> Iterator[NodeFile]:
        yield self.make_file(self.declaration)
        yield self.make_file(self.declaration.event, self.directory / "event")
        yield self.make_file(self.declaration.event.classes, self.directory / "event")

    @classmethod
    def of(cls, declaration: ModuleDeclaration, name: str, directory: Path) -> Self:
        """The node of what VECTOR, the extension `name`, adds, read at `directory`."""
        registers, group_augmentations = RegisterExtensionDirectoryNode.of(
            declaration.registers, declaration.registers.groups, None, "registers", directory / "registers", directory
        )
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
                declaration.event.classes, directory / "event", directory
            ),
            size=SizeNode.of(declaration.size, "size", directory, directory),
            cpuid=ItemCollectionNode.of(declaration.cpuid, "cpuid", directory / "cpuid", directory, CpuidIndexNode.of),
            ea=ItemCollectionNode.of(declaration.ea, "ea", directory / "ea", directory, EaProfileNode.of),
            state_records=ItemCollectionNode.of(
                declaration.state_records, "state_records", directory / "state_records", directory, StateRecordNode.of
            ),
        )
