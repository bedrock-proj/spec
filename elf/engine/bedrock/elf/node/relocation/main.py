"""`relocation.yaml` under `relocations/` as a node: a relocation and the instructions it applies to."""

from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Self

from bedrock.elf.declaration.relocation.main import RelocationDeclaration
from bedrock.elf.declaration.relocation.place import RelocationPlaceDeclaration
from bedrock.isa.node.ea.form.main import EaFormNode
from bedrock.isa.node.instruction.main import InstructionNode
from bedrock.node.main import Node
from bedrock.node.reference import NodeReference


@dataclass(frozen=True, slots=True, kw_only=True)
class RelocationNode(Node):
    """A relocation: an instruction place names an EA form or instructions."""

    declaration: RelocationDeclaration

    @property
    def references(self) -> Iterator[NodeReference]:
        for place in self.declaration.places:
            if isinstance(place, RelocationPlaceDeclaration):
                if place.form is not None:
                    yield NodeReference(place.form, nodes=(EaFormNode,))
                if place.instruction is not None:
                    yield NodeReference(place.instruction, nodes=(InstructionNode,))
                for instruction in place.instructions:
                    yield NodeReference(instruction, nodes=(InstructionNode,))

    @classmethod
    def of(cls, declaration: RelocationDeclaration, name: str, directory: Path, module: Path | None) -> Self:
        """The node of `declaration`, read at `directory`."""
        return cls(name=name, directory=directory, module=module, declaration=declaration)
