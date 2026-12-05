"""What the TableGen module of each operand kind gives: the operand record of an operand, how the assembly string
writes it, and what it adds to the instruction record. The module of a kind sits at the relative path of the kind's
model module, under `bedrock.tablegen` or under `bedrock.<extension>.tablegen` for a kind an extension adds.
"""

from __future__ import annotations

import importlib
import importlib.util
from abc import ABC, abstractmethod
from collections.abc import Collection, Mapping
from dataclasses import dataclass, field
from typing import Any, ClassVar, Protocol

from bedrock.declaration.error import LoadError
from bedrock.instruction import Instruction
from bedrock.instruction.encoding import InstructionRecord
from bedrock.instruction.form import InstructionForm, Variant
from bedrock.instruction.operand import Operand, Place, Scale, WidthMixin
from bedrock.register import Register
from bedrock.register.width import WidthRule
from bedrock.size import Size

# TableGen lexer keywords (llvm/lib/TableGen/TGLexer.cpp), which cannot name a field of a record.
_KEYWORDS = frozenset(
    {
        "int",
        "bit",
        "bits",
        "string",
        "list",
        "code",
        "dag",
        "class",
        "def",
        "true",
        "false",
        "foreach",
        "defm",
        "defset",
        "deftype",
        "multiclass",
        "field",
        "let",
        "in",
        "defvar",
        "include",
        "if",
        "then",
        "else",
        "assert",
        "dump",
    }
)


def field_name(operand: str) -> str:
    """The name of the instruction record's field that holds `operand`: its name, with `_` after a keyword."""
    return operand + "_" if operand in _KEYWORDS else operand


class OperandRecord(Protocol):
    """An operand record; the template of the module that defines its type writes it with the macro `record`."""

    @property
    def name(self) -> str: ...


@dataclass(frozen=True)
class AllowedValueRun:
    """An inclusive run of values in the allowed-value set `set_id`."""

    set_id: int
    start: int
    end: int


@dataclass
class OperandRecords:
    """The operand records of the instruction records, each once, in the order the instructions first use them."""

    records: dict[str, OperandRecord] = field(default_factory=dict)
    fixed_registers: dict[str, Register] = field(default_factory=dict)
    _allowed: dict[frozenset[int], int] = field(default_factory=dict)
    _ordinals: dict[str, int] = field(default_factory=dict)

    def add(self, record: OperandRecord) -> str:
        """Keep `record` and give its name; two different records may not share a name."""
        kept = self.records.setdefault(record.name, record)
        if kept != record:
            raise LoadError(f"two operand records are named {record.name}")
        return record.name

    def ordinal(self, name: str) -> int:
        """The number of the record `name` in the order of first use."""
        return self._ordinals.setdefault(name, len(self._ordinals))

    def allowed_set(self, values: Collection[int] | None) -> int:
        """The number of the set of allowed values `values` from 1 in the order of first use, or 0 for any value."""
        return 0 if values is None else self._allowed.setdefault(frozenset(values), len(self._allowed) + 1)

    def allowed_runs(self) -> tuple[AllowedValueRun, ...]:
        """Each allowed-value set as its runs of consecutive values."""
        runs: list[AllowedValueRun] = []
        for values, number in self._allowed.items():
            ordered = sorted(values)
            start = ordered[0]
            for previous, value in zip(ordered, ordered[1:], strict=False):
                if value != previous + 1:
                    runs.append(AllowedValueRun(number, start, previous))
                    start = value
            runs.append(AllowedValueRun(number, start, ordered[-1]))
        return tuple(runs)

    def fixed(self, register: Register) -> None:
        """Note that an operand names `register` alone, so it needs a one-register class."""
        self.fixed_registers.setdefault(register.identity, register)


@dataclass(frozen=True)
class Context:
    """One instruction record: a variant of a form, with the values of the operands that split the form into
    records (the size, and the tables that the mnemonic spells) and the operation size they give.
    """

    address_bits: int
    instruction: Instruction
    form: InstructionForm
    variant: Variant
    encoding: InstructionRecord
    values: Mapping[str, int]
    size: Size | None
    records: OperandRecords
    where: str

    def place(self, operand: Operand) -> Place:
        if any(found is operand for found in self.form.fields.values()):
            return Place.FIELD
        if any(found is operand for found in self.form.payload.values()):
            return Place.PAYLOAD
        return Place.FIXED

    def bits(self, operand: Operand) -> int:
        """The bits that hold `operand` in the variant."""
        return self.form.widths(self.variant)[operand.name]

    def allowed(self, operand: Operand) -> frozenset[int] | None:
        """The encodings of `operand` that its declaration allows in the variant, or None for all of them."""
        return operand.allowed_encodings(self.bits(operand), self.where)

    def width(self, operand: Operand) -> int | None:
        """The bits of the value of `operand`, or None when it has no width or an implementation sets it."""
        if not isinstance(operand, WidthMixin):
            return None
        bits = operand.resolve_value_bits(
            self.form.operands_by_name, None if self.size is None else self.size.bits, self.where
        )
        return None if isinstance(bits, WidthRule) else bits

    def scale(self, operand: WidthMixin) -> Scale:
        return operand.resolve_scale(
            self.form.operands_by_name, None if self.size is None else self.size.bits, self.where
        )


class OperandKind[O: Operand](ABC):
    """The TableGen part of one operand kind. Each subclass names the model type it takes."""

    operand_type: ClassVar[type[Operand]]
    _by_type: ClassVar[dict[type[Operand], OperandKind[Any]]] = {}

    def __init_subclass__(cls, **kwargs: Any) -> None:
        super().__init_subclass__(**kwargs)
        if "operand_type" in vars(cls):
            OperandKind._by_type[cls.operand_type] = cls()

    @abstractmethod
    def record(self, operand: O, context: Context) -> str:
        """Keep the operand record of `operand` in `context.records` and give its name."""

    def written(self, operand: O, context: Context) -> tuple[str, list[tuple[str, Operand]]]:
        """How the assembly string writes `operand`, and the `(operand record, operand)` of each `ins` entry."""
        return "$" + field_name(operand.name), [(self.record(operand, context), operand)]

    def parts(self, operand: O) -> list[Operand]:
        """The operands that `operand` is made of; itself unless it puts several together."""
        return [operand]

    def body_requires(self, operand: O, context: Context) -> int | None:
        """What the instruction record requires of the instruction that follows it, if anything."""
        return None


def _module(model: str) -> str | None:
    """The TableGen module at the relative path of the model module `model`: under `bedrock.<extension>.tablegen` for
    the module of an extension that has one, else under `bedrock.tablegen`.
    """
    root, _, rest = model.partition(".")
    head, _, tail = rest.partition(".")
    if importlib.util.find_spec(f"{root}.{head}") is not None and importlib.util.find_spec(f"{root}.{head}.tablegen"):
        candidate = f"{root}.{head}.tablegen.{tail}"
    else:
        candidate = f"{root}.tablegen.{rest}"
    return candidate if importlib.util.find_spec(candidate) is not None else None


def kind(operand: Operand) -> OperandKind[Any]:
    """The TableGen part of the kind of `operand`, from the module of its type or of the nearest type it extends."""
    for cls in type(operand).__mro__:
        if cls not in OperandKind._by_type and issubclass(cls, Operand):
            module = _module(cls.__module__)
            if module is not None:
                importlib.import_module(module)
        if cls in OperandKind._by_type:
            return OperandKind._by_type[cls]
    raise LoadError(f"no TableGen module takes operand {operand.name} ({type(operand).__name__})")
