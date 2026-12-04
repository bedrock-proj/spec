"""Where a relocation field is: a data word, a field of an instruction operand, the payload of an EA form, an
instruction that a marker relocation points at, or the place of the relocation that a marker relocation marks (U-149).
"""

from __future__ import annotations

from collections.abc import Callable, Iterator
from dataclasses import dataclass
from typing import Annotated, Any, Literal

from pydantic import BaseModel, BeforeValidator, ConfigDict, PlainValidator, ValidationInfo

from bedrock.ea.form import EaForm
from bedrock.ea.form.compact import CompactForm
from bedrock.elf.words import TableWords
from bedrock.entity import Entity
from bedrock.errors import LoadError
from bedrock.instruction import Instruction
from bedrock.instruction.operand import Operand, operand_type
from bedrock.loader.context import validation
from bedrock.loader.registry import Registry
from bedrock.ref import Ref

# The width of a relocation field: bits, a ULEB128 number as long as the object gives it, or the symbol's size.
ULEB128 = "uleb128"
SYMBOL_SIZE = "variable"
Width = int | Literal["uleb128", "variable"]
# The widths of a field that data holds. A 6-bit field is bits 5 through 0 of a byte.
DATA_WIDTHS: tuple[Width, ...] = (6, 8, 16, 32, 64, 128, ULEB128, SYMBOL_SIZE)


def _operand_type(value: Any, info: ValidationInfo) -> type[Operand]:
    if isinstance(value, type) and issubclass(value, Operand):
        return value
    context = validation(info)
    if context is None or not isinstance(value, str):
        raise ValueError("an operand kind is looked up only while loading")
    return operand_type(value, context)


# An operand type that the relocation names by its kind.
OperandType = Annotated[type[Operand], PlainValidator(_operand_type)]
# How a phrase writes a declaration that it names: its path in a message, its name in the document.
Write = Callable[[Entity], str]


class WidthWords(BaseModel):
    """What the relocation tables write for each width that is not a number of bits."""

    model_config = ConfigDict(extra="forbid")

    uleb128: TableWords
    variable: TableWords

    def name(self, width: Width) -> str:
        """The width as the relocation tables write it: 32-bit, or the words of a width that is not bits."""
        if width == ULEB128:
            return self.uleb128.description
        if width == SYMBOL_SIZE:
            return self.variable.description
        return f"{width}-bit"


class PlaceWords(BaseModel):
    """What the relocation tables write for each kind of place, and for the field of each kind of operand."""

    model_config = ConfigDict(extra="forbid", arbitrary_types_allowed=True)

    data: TableWords
    form: TableWords
    instruction: TableWords
    relocation: TableWords
    operands: dict[OperandType, TableWords]

    def operand(self, kind: type[Operand]) -> str:
        found = self.operands.get(kind)
        if found is None:
            raise LoadError(f"the relocation words name no operand of kind {kind.kind_name()}")
        return found.description


@dataclass(frozen=True)
class Field:
    """A field that a place has: the instruction, EA form or data that has it, its width, and whether the
    instruction adds the value it holds to its own address.
    """

    owner: str
    bits: Width
    relative: bool = False


class Place(BaseModel):
    """Where a relocation field is."""

    model_config = ConfigDict(extra="forbid")

    def fields(self, registry: Registry) -> Iterator[Field]:
        """Each field of the place. Needs resolved references."""
        raise NotImplementedError

    def name(self, words: PlaceWords, write: Write) -> str:
        """The place as the relocation tables write it, each declaration it names written by write. Needs resolved
        references.
        """
        raise NotImplementedError


class DataPlace(Place):
    """A data word in a section."""

    data: Literal[True] = True

    def fields(self, registry: Registry) -> Iterator[Field]:
        for width in DATA_WIDTHS:
            yield Field("data", width)

    def name(self, words: PlaceWords, write: Write) -> str:
        return words.data.description


class OperandPlace(Place):
    """The field of an operand of a kind, in the named instructions or in every instruction with such an operand. A
    payload is a field; a field in the encoding is one when it is one whole byte of the instruction.
    """

    model_config = ConfigDict(arbitrary_types_allowed=True)

    operand: OperandType
    instructions: list[Ref[Instruction]] = []

    def fields(self, registry: Registry) -> Iterator[Field]:
        chosen = [ref.get() for ref in self.instructions] or registry.all(Instruction)
        for instruction in chosen:
            for bits, relative in sorted(_operand_fields(instruction, self.operand)):
                yield Field(instruction.path, bits, relative)

    def name(self, words: PlaceWords, write: Write) -> str:
        operand = words.operand(self.operand)
        if not self.instructions:
            return f"{operand} of any instruction"
        return f"{operand} of {', '.join(write(ref.get()) for ref in self.instructions)}"


def _operand_fields(instruction: Instruction, kind: type[Operand]) -> set[tuple[int, bool]]:
    """The width of each field of an operand of type kind in the instruction's records, and whether it is relative."""
    found: set[tuple[int, bool]] = set()
    for form in instruction.forms:
        for variant in form.variants:
            record = form.record(variant)
            for field in record.fields:
                if isinstance(field.operand, kind) and field.site.whole_byte():
                    found.add((field.site.bits, field.site.relative))
            for payload in record.payloads:
                if isinstance(payload.operand, kind):
                    found.add((payload.bits, payload.relative))
    return found


class FormPlace(Place):
    """The payload of an EA form: a displacement, an absolute address or an immediate."""

    form: Ref[EaForm]

    def fields(self, registry: Registry) -> Iterator[Field]:
        form = self.form.get()
        address = form.memory_address()
        relative = address is not None and address.relative()
        if isinstance(form, CompactForm):
            for encoding in form.encodings():
                if encoding.payload is not None:
                    yield Field(form.path, encoding.payload.bits, relative)

    def name(self, words: PlaceWords, write: Write) -> str:
        return f"{write(self.form.get())} {words.form.description}"


class InstructionPlace(Place):
    """An instruction that a marker relocation points at; the relocation has no field."""

    instruction: Ref[Instruction]

    def fields(self, registry: Registry) -> Iterator[Field]:
        yield Field(self.instruction.get().path, 0)

    def name(self, words: PlaceWords, write: Write) -> str:
        return f"{write(self.instruction.get())} {words.instruction.description}"


class RelocationPlace(Place):
    """The place of the relocation that a marker relocation marks: the entry just before the marker in its relocation
    section. The marker has no field.
    """

    relocation: Literal[True] = True

    def fields(self, registry: Registry) -> Iterator[Field]:
        yield Field("relocation", 0)

    def name(self, words: PlaceWords, write: Write) -> str:
        return words.relocation.description


def _flag(value: Any) -> Any:
    return {value: True} if value in ("data", "relocation") else value


AnyPlace = Annotated[DataPlace | OperandPlace | FormPlace | InstructionPlace | RelocationPlace, BeforeValidator(_flag)]
