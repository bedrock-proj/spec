"""`isa/extensions/VECTORFP/` as a node: what VECTORFP adds there."""

from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Self

from bedrock.fp.node.float_flags import float_flag_failures
from bedrock.isa.node.extension_addition import ExtensionAdditionNode
from bedrock.isa.node.instruction.main import InstructionNode
from bedrock.node.failure import NodeFailure
from bedrock.node.item_collection import ItemCollectionNode
from bedrock.node.tree import SpecificationTree
from bedrock.vectorfp.declaration.module import ModuleDeclaration


@dataclass(frozen=True, slots=True, kw_only=True)
class ModuleNode(ExtensionAdditionNode):
    """What VECTORFP adds: its instructions, which take FP's `fflags`."""

    declaration: ModuleDeclaration

    def check(self, tree: SpecificationTree) -> Iterator[NodeFailure]:
        """Every instruction's `fflags` names fields of the register whose role is `fflags` (D10)."""
        flags = {name: item.fflags for name, item in self.declaration.instructions.items.items()}
        yield from float_flag_failures(flags, self.instructions.items, tree)

    @classmethod
    def of(cls, declaration: ModuleDeclaration, name: str, directory: Path) -> Self:
        """The node of what VECTORFP, the extension `name`, adds, read at `directory`."""
        return cls(
            name=name,
            directory=directory,
            module=directory,
            declaration=declaration,
            instructions=ItemCollectionNode.of(
                declaration.instructions, "instructions", directory / "instructions", directory, InstructionNode.of
            ),
        )
