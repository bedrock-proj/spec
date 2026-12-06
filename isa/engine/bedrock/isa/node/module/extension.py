"""`isa/extensions/<X>/` of an extension that adds only instructions of the base module's type (WAIT), as a node."""

from dataclasses import dataclass
from pathlib import Path
from typing import Self

from bedrock.isa.declaration.module.extension import ModuleExtensionDeclaration
from bedrock.isa.node.extension_addition import ExtensionAdditionNode
from bedrock.isa.node.instruction.main import InstructionNode
from bedrock.node.item_collection import ItemCollectionNode


@dataclass(frozen=True, slots=True, kw_only=True)
class ModuleExtensionNode(ExtensionAdditionNode):
    """What WAIT adds: its instructions."""

    declaration: ModuleExtensionDeclaration

    @classmethod
    def of(cls, declaration: ModuleExtensionDeclaration, name: str, directory: Path) -> Self:
        """The node of what the extension `name`, which adds only instructions, adds, read at `directory`."""
        return cls(
            name=name,
            directory=directory,
            module=directory,
            declaration=declaration,
            instructions=ItemCollectionNode.of(
                declaration.instructions, "instructions", directory / "instructions", directory, InstructionNode.of
            ),
        )
