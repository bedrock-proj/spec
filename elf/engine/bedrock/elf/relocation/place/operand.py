"""The field of an instruction operand of a kind: a relocation place (U-149)."""

from __future__ import annotations

from collections.abc import Iterator

from pydantic import Field

from bedrock.declaration.reference import Ref
from bedrock.elf.relocation.place import FieldSite, Place, Width
from bedrock.instruction import Instruction
from bedrock.size import BYTE
from bedrock.specification import Isa


class OperandPlace(Place):
    """The field of an operand of a kind, in the named instructions or in every instruction with such an operand. A
    payload is a field; a field in the encoding is one when it is one whole byte of the instruction.
    """

    operand: str = Field(min_length=1)
    instructions: tuple[Ref[Instruction], ...] = ()

    def chosen(self, isa: Isa) -> tuple[Instruction, ...]:
        """The named instructions, or every instruction. Needs resolved references."""
        return tuple(ref.target for ref in self.instructions) or isa.instructions()

    def fields(self, isa: Isa, width: Width) -> Iterator[FieldSite]:
        for instruction in self.chosen(isa):
            for bits, relative in sorted(self._fields_of(instruction)):
                yield FieldSite(instruction.path, bits, relative)

    def _fields_of(self, instruction: Instruction) -> set[tuple[int, bool]]:
        found: set[tuple[int, bool]] = set()
        for form in instruction.forms:
            for variant in form.variants:
                record = form.record(variant)
                for field in record.fields:
                    whole_byte = field.site.bits == BYTE and field.site.start % BYTE == 0
                    if field.operand.kind == self.operand and whole_byte:
                        found.add((field.site.bits, field.site.relative))
                for payload in record.payloads:
                    if payload.operand.kind == self.operand:
                        found.add((payload.bits, payload.relative))
        return found

    def describe(self) -> str:
        if not self.instructions:
            return f"the {self.operand} operand of any instruction"
        return f"the {self.operand} operand of {', '.join(str(ref.path) for ref in self.instructions)}"
