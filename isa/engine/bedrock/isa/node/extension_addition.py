"""What an extension adds in its directory, as a node: the parent type of every extension's."""

from collections.abc import Iterator, Mapping
from dataclasses import dataclass

from bedrock.declaration.directory import DirectoryDeclaration
from bedrock.isa.node.control_register_augmentation import ControlRegisterAugmentation
from bedrock.isa.node.event.class_augmentation import ProcessorEventClassAugmentation
from bedrock.isa.node.event.frame.augmentation import ProcessorEventFrameAugmentation
from bedrock.isa.node.instruction.main import InstructionNode
from bedrock.isa.node.register.extension_directory import RegisterExtensionDirectoryNode
from bedrock.isa.node.register.group_augmentation import RegisterGroupAugmentation
from bedrock.node.file import NodeFile
from bedrock.node.item_collection import ItemCollectionNode
from bedrock.node.main import Node


@dataclass(frozen=True, slots=True, kw_only=True)
class ExtensionAdditionNode(Node):
    """What an extension adds under `isa/extensions/<X>/`, made by the extension's package from its declaration, every
    node with the extension's directory as `module`. The base module's entry point joins it to the extension's item in
    its list, whose node then has these children (ADR 0058).

    Every extension adds `instructions`; one that adds register groups has `registers`. The augmentations are what it
    adds to base items, in the order its files list them; they are no nodes here, and the entry point adds them to the
    base items they name.
    """

    declaration: DirectoryDeclaration
    instructions: ItemCollectionNode[InstructionNode]
    registers: RegisterExtensionDirectoryNode | None = None
    register_group_augmentations: tuple[RegisterGroupAugmentation, ...] = ()
    event_class_augmentations: tuple[ProcessorEventClassAugmentation, ...] = ()
    control_register_augmentations: tuple[ControlRegisterAugmentation, ...] = ()
    frame_augmentations: tuple[ProcessorEventFrameAugmentation, ...] = ()

    @property
    def children(self) -> Mapping[str, Node]:
        if self.registers is None:
            return {"instructions": self.instructions}
        return {"instructions": self.instructions, "registers": self.registers}

    @property
    def files(self) -> Iterator[NodeFile]:
        yield self.make_file(self.declaration)
