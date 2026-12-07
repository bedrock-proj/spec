"""`size.yaml` as a node: a module's sizes and size sets."""

from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Self

from bedrock.declaration.main import Declaration
from bedrock.isa.declaration.size.main import GenericSizeDeclaration
from bedrock.isa.declaration.size.operand import GenericOperandSizeDeclaration
from bedrock.node.main import Node

if TYPE_CHECKING:
    from bedrock.node.tree import SpecificationTree


@dataclass(frozen=True, slots=True, kw_only=True)
class SizeNode(Node):
    """The sizes of a module: `#<name>` is a size or a size set."""

    declaration: GenericSizeDeclaration[GenericOperandSizeDeclaration[object]]

    def find_member(self, names: Sequence[str], tree: "SpecificationTree") -> Declaration | None:
        if len(names) != 1:
            return None
        sizes = [size for size in self.declaration.sizes if size.name == names[0]]
        return sizes[0] if sizes else self.declaration.sets.get(names[0])

    @classmethod
    def of(
        cls,
        declaration: GenericSizeDeclaration[GenericOperandSizeDeclaration[object]],
        name: str,
        directory: Path,
        module: Path | None,
    ) -> Self:
        """The node of `declaration`, read at `directory`."""
        return cls(name=name, directory=directory, module=module, declaration=declaration)
