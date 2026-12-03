"""Where a relocation field is: a data word, a field of an instruction operand, the payload of an EA form, or an
instruction that a marker relocation points at (U-149).
"""

from __future__ import annotations

from collections.abc import Iterator
from typing import Annotated, Any, Literal

from pydantic import BaseModel, BeforeValidator, ConfigDict

from bedrock.ea.form import EaForm
from bedrock.ea.form.compact import CompactForm
from bedrock.instruction import Instruction
from bedrock.loader.registry import Registry
from bedrock.ref import Ref

BYTE = 8
# The widths of a data word a relocation writes.
DATA_BITS = (8, 16, 32, 64, 128)
# An operand kind whose fields a relocation can write.
OperandKind = Literal["immediate", "relative_target"]


class Place(BaseModel):
    """Where a relocation field is."""

    model_config = ConfigDict(extra="forbid")

    def widths(self, registry: Registry) -> Iterator[tuple[str, int]]:
        """Each site of the place that has a field, with the field's width. Needs resolved references."""
        raise NotImplementedError


class DataPlace(Place):
    """A data word in a section."""

    data: Literal[True] = True

    def widths(self, registry: Registry) -> Iterator[tuple[str, int]]:
        for bits in DATA_BITS:
            yield "data", bits


class OperandPlace(Place):
    """The field of an operand of a kind, in the named instructions or in every instruction with such an operand. A
    payload is a field; a field in the encoding is one when it is one whole byte of the instruction.
    """

    operand: OperandKind
    instructions: list[Ref[Instruction]] = []

    def widths(self, registry: Registry) -> Iterator[tuple[str, int]]:
        chosen = [ref.get() for ref in self.instructions] or [
            entity for entity in registry if isinstance(entity, Instruction)
        ]
        for instruction in chosen:
            for bits in _operand_widths(instruction, self.operand):
                yield instruction.path, bits


def _operand_widths(instruction: Instruction, kind: str) -> set[int]:
    found = set()
    for form in instruction.forms:
        framing = form.opcode_space.get().framing.width
        for variant in form.variants:
            for letter, operand in form.fields.labelled():
                if operand.kind_name() != kind or letter not in variant.encoding.letters:
                    continue
                run = variant.encoding.run(letter)
                start = framing + variant.encoding.width - 1 - run.msb
                if run.width == BYTE and start % BYTE == 0:
                    found.add(BYTE)
            for name, bits in variant.bits.items():
                operand = form.payload.label(name)
                if operand is not None and operand.kind_name() == kind:
                    found.add(bits)
    return found


class FormPlace(Place):
    """The payload of an EA form: a displacement, an absolute address or an immediate."""

    form: Ref[EaForm]

    def widths(self, registry: Registry) -> Iterator[tuple[str, int]]:
        form = self.form.get()
        if isinstance(form, CompactForm):
            for encoding in form.encodings():
                if encoding.payload is not None and isinstance(getattr(encoding.payload, "bits", None), int):
                    yield form.path, encoding.payload.bits


class InstructionPlace(Place):
    """An instruction that a marker relocation points at; the relocation has no field."""

    instruction: Ref[Instruction]

    def widths(self, registry: Registry) -> Iterator[tuple[str, int]]:
        yield self.instruction.get().path, 0


def _data(value: Any) -> Any:
    return {"data": True} if value == "data" else value


AnyPlace = Annotated[DataPlace | OperandPlace | FormPlace | InstructionPlace, BeforeValidator(_data)]
