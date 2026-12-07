"""`isa/extensions/FP/` as a node: what FP adds there."""

from collections.abc import Iterator, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Self

from bedrock.fp.declaration.module import ModuleDeclaration
from bedrock.fp.node.float_condition import FloatConditionNode
from bedrock.fp.node.float_flags import check_float_flags
from bedrock.isa.node.cpuid.index import CpuidIndexNode
from bedrock.isa.node.ea.profile import EaProfileNode
from bedrock.isa.node.event.class_augmentation import ProcessorEventClassAugmentation
from bedrock.isa.node.extension_addition import ExtensionAdditionNode
from bedrock.isa.node.instruction.main import InstructionNode
from bedrock.isa.node.register.extension_directory import RegisterExtensionDirectoryNode
from bedrock.isa.node.size.main import SizeNode
from bedrock.isa.node.state_record.main import StateRecordNode
from bedrock.node.failure import NodeFailure
from bedrock.node.file import NodeFile
from bedrock.node.item_collection import ItemCollectionNode
from bedrock.node.main import Node
from bedrock.node.tree import SpecificationTree


@dataclass(frozen=True, slots=True, kw_only=True)
class ModuleNode(ExtensionAdditionNode):
    """What FP adds: its conditions, sizes, CPUID indices, EA profiles, state records, instructions, register groups
    and register formats. Its event class directories are augmentations of base event classes."""

    declaration: ModuleDeclaration
    float_condition: FloatConditionNode
    size: SizeNode
    cpuid: ItemCollectionNode[CpuidIndexNode]
    ea: ItemCollectionNode[EaProfileNode]
    state_records: ItemCollectionNode[StateRecordNode]

    @property
    def children(self) -> Mapping[str, Node]:
        return {
            **super(ModuleNode, self).children,
            "float_condition": self.float_condition,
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

    def check(self, tree: SpecificationTree) -> Iterator[NodeFailure]:
        """Every instruction's `fflags` names fields of the register whose role is `fflags` (D10)."""
        flags = {name: item.fflags for name, item in self.declaration.instructions.items.items()}
        yield from check_float_flags(flags, self.instructions.items, tree)

    @classmethod
    def of(cls, declaration: ModuleDeclaration, name: str, directory: Path) -> Self:
        """The node of what FP, the extension `name`, adds, read at `directory`."""
        registers, group_augmentations = RegisterExtensionDirectoryNode.of(
            declaration.registers,
            declaration.registers.groups,
            declaration.registers.formats,
            "registers",
            directory / "registers",
            directory,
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
            float_condition=FloatConditionNode.of(declaration.float_condition, "float_condition", directory, directory),
            size=SizeNode.of(declaration.size, "size", directory, directory),
            cpuid=ItemCollectionNode.of(declaration.cpuid, "cpuid", directory / "cpuid", directory, CpuidIndexNode.of),
            ea=ItemCollectionNode.of(declaration.ea, "ea", directory / "ea", directory, EaProfileNode.of),
            state_records=ItemCollectionNode.of(
                declaration.state_records, "state_records", directory / "state_records", directory, StateRecordNode.of
            ),
        )
