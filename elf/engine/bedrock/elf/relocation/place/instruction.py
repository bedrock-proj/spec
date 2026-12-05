"""An instruction that a marker relocation points at: a relocation place without a field (U-149)."""

from __future__ import annotations

from collections.abc import Iterator

from bedrock.declaration.reference import Ref
from bedrock.elf.relocation.place import FieldSite, Place, Width
from bedrock.instruction import Instruction
from bedrock.specification import Isa


class InstructionPlace(Place):
    """An instruction that a marker relocation points at; the relocation has no field."""

    instruction: Ref[Instruction]

    def fields(self, isa: Isa, width: Width) -> Iterator[FieldSite]:
        yield FieldSite(self.instruction.path, 0)

    def describe(self) -> str:
        return f"the instruction {self.instruction.path}"
