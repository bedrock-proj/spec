"""How each kind of instruction operand appears in the records (design D4).

A renderer either splits the form into one record per value of the operand (an operation size, a condition in the
mnemonic) or gives the TableGen operand type that the record lists.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Iterable
from dataclasses import dataclass, field
from typing import Any, ClassVar

from bedrock.errors import LoadError
from bedrock.instruction import Instruction
from bedrock.instruction.form import Form, FormVariant
from bedrock.instruction.operand import Operand
from bedrock.instruction.operand.place import Place
from bedrock.local_name import LocalName
from bedrock.ref import Ref
from bedrock.size import Size
from bedrock.tablegen.register import Registers
from bedrock.tablegen.td import Record, field_name


@dataclass(frozen=True)
class Choice:
    """One value of an operand that splits the form: its field value, its name, the operation size it sets and the
    other spellings of its name.
    """

    value: int
    name: str
    size: Size | None = None
    aliases: tuple[str, ...] = ()


@dataclass
class Definitions:
    """The operand definitions that the records use, each written once."""

    registers: Registers
    records: dict[str, Record] = field(default_factory=dict)
    numbers: dict[str, int] = field(default_factory=dict)
    # Each set of values that an operand allows, by its number; 0 is every value.
    allowed: dict[frozenset[int], int] = field(default_factory=dict)

    def number(self, name: str) -> int:
        """A number for the name, the same each time, given in the order of first use."""
        return self.numbers.setdefault(name, len(self.numbers))

    def allowed_set(self, values: frozenset[int] | None) -> int:
        """The number of a set of allowed values, from 1 in the order of first use, or 0 for every value."""
        return 0 if values is None else self.allowed.setdefault(values, len(self.allowed) + 1)

    def allowed_records(self) -> list[Record]:
        """A BedrockAllowedValue row for each run of consecutive values of each set (design D3)."""
        rows = []
        for values, number in self.allowed.items():
            ordered = sorted(values)
            start = previous = ordered[0]
            for value in ordered[1:] + [None]:
                if value is not None and value == previous + 1:
                    previous = value
                    continue
                rows.append(Record("", [f"BedrockAllowedValue<{number}, {start}, {previous}>"]))
                if value is not None:
                    start = previous = value
        return rows

    def define(self, name: str, *parents: str) -> str:
        record = Record(name, list(parents))
        if name in self.records and self.records[name].text() != record.text():
            raise LoadError(f"two operand definitions are named {name}")
        self.records[name] = record
        return name


@dataclass
class Context:
    """One record of a form: the variant, the choices of the splitting operands and the definitions collected."""

    instruction: Instruction
    form: Form
    variant: FormVariant
    choices: dict[str, Choice]
    definitions: Definitions
    where: str

    @property
    def size(self) -> Size | None:
        sizes = [choice.size for choice in self.choices.values() if choice.size is not None]
        return sizes[0] if sizes else None

    def place(self, operand: Operand) -> Place:
        if any(found is operand for found in self.form.fields):
            return Place.FIELD
        if any(found is operand for found in self.form.payload):
            return Place.PAYLOAD
        return Place.FIXED

    @property
    def header_bits(self) -> int:
        return len(self.form.opcode_space.get().framing.text) + len(self.variant.encoding.text)

    def header_run(self, operand: Operand) -> tuple[int, int]:
        """The lowest header bit and the width of a field operand, with bit header_bits - 1 the first bit of byte 0."""
        letter = next(letter for letter, found in self.form.fields.labelled() if found is operand)
        encoding = self.variant.encoding.text
        last = encoding.rindex(letter)
        return len(encoding) - 1 - last, self.variant.encoding.run(letter).width

    def field_bits(self, operand: Operand) -> int:
        """The bits of a field operand in this variant, or the payload bits of a payload operand."""
        if self.place(operand) is Place.PAYLOAD:
            return self.variant.bits[operand.name]
        letter = next(letter for letter, found in self.form.fields.labelled() if found is operand)
        return self.variant.encoding.run(letter).width

    def allowed(self, operand: Operand) -> frozenset[int] | None:
        """The values that decode takes for the operand in this variant, as the Sail decode checks them; None is every
        value.
        """
        if self.place(operand) is Place.PAYLOAD:
            return operand.payload_values(self.variant.bits[operand.name], self.where)
        letter = next(letter for letter, found in self.form.fields.labelled() if found is operand)
        return operand.field_values(letter, self.variant.encoding.run(letter).width, self.where)

    def width(self, operand: Any) -> int | None:
        """The bits of the value that the operand reads or writes, or None when it states no width."""
        width = getattr(operand, "width", None)
        if width is None:
            return None
        if isinstance(width, Ref):
            target = width.get()
            assert isinstance(target, Size)
            return target.bytes * 8
        assert isinstance(width, LocalName)
        target = width.get()
        if target.sets_size:
            if self.size is None:
                raise LoadError(f"{self.where}: {operand.name} takes the width of {target.name}, which has no value")
            return self.size.bytes * 8
        return self.width(target)


class OperandRenderer[O: Operand](ABC):
    """The records of one kind of operand."""

    operand_type: ClassVar[type[Operand]]

    def choices(self, operand: O, context_where: str) -> list[Choice] | None:
        """The values the form splits into, or None when the operand is an operand of the record."""
        return None

    def mnemonic(self, operand: O, text: str, choice: Choice) -> str:
        """The mnemonic with the choice of a splitting operand written into it."""
        return text

    def signed_payload(self, operand: O) -> bool:
        """Whether the operand's payload is a two's-complement value that its reader sign-extends."""
        return bool(getattr(operand, "signed", False))

    def record_lines(self, operand: O, context: Context) -> list[str]:
        """Lines that the operand adds to the body of its record."""
        return []

    @abstractmethod
    def operand(self, operand: O, context: Context) -> str:
        """The TableGen operand type of the operand in the record."""

    def written(self, operand: O, context: Context, renderers: Renderers) -> tuple[str, list[tuple[str, Operand]]]:
        """The asm string of the operand's place in the syntax and the record operands in it, each with its TableGen
        operand type: the operand itself, unless it is written as other operands of the form (an address).
        """
        return "$" + field_name(operand.name), [(self.operand(operand, context), operand)]


class Renderers:
    """The renderer of each operand type, the base's and each extension's (RENDERERS of bedrock.<unit>.tablegen)."""

    def __init__(self, renderers: Iterable[OperandRenderer[Any]]) -> None:
        self._by_type: dict[type[Operand], OperandRenderer[Any]] = {}
        for renderer in renderers:
            if renderer.operand_type in self._by_type:
                raise LoadError(f"two TableGen renderers take {renderer.operand_type.__name__}")
            self._by_type[renderer.operand_type] = renderer

    def of(self, operand: Operand, where: str) -> OperandRenderer[Any]:
        renderer = self._by_type.get(type(operand))
        if renderer is None:
            raise LoadError(f"{where}: no TableGen renderer takes operand {operand.name} ({type(operand).__name__})")
        return renderer
