"""One encoded form of an instruction."""

from __future__ import annotations

from collections.abc import Iterator
from enum import StrEnum
from typing import Annotated, Any

from pydantic import BaseModel, ConfigDict, Field, PlainValidator, ValidationInfo, model_validator

from bedrock.bits import BitPatternField
from bedrock.collection import Collection
from bedrock.cpuid.field import CpuidField
from bedrock.ea.form import COMPACT_BITS
from bedrock.errors import LoadError
from bedrock.instruction.opcode_space import OpcodeSpaceClass, check_encoding
from bedrock.instruction.operand import Operand
from bedrock.instruction.operand.address import AddressOperand
from bedrock.instruction.operand.constraint import ValueConstraintMixin
from bedrock.instruction.operand.control_register import ControlRegisterOperand
from bedrock.instruction.operand.displacement import DisplacementOperand
from bedrock.instruction.operand.ea import EaOperand
from bedrock.instruction.operand.fixed import FixedOperandMixin
from bedrock.instruction.operand.fixed_immediate import FixedImmediateOperand
from bedrock.instruction.operand.fixed_register import FixedRegisterOperand
from bedrock.instruction.operand.fixed_size import FixedSizeOperand
from bedrock.instruction.operand.immediate import ImmediateOperand
from bedrock.instruction.operand.next_instruction import NextInstructionOperand
from bedrock.instruction.operand.register import RegisterOperand
from bedrock.instruction.operand.register_pair import RegisterPairOperand
from bedrock.instruction.operand.relative_target import RelativeTargetOperand
from bedrock.instruction.operand.size import SizeOperand
from bedrock.instruction.operand.table import TableOperand
from bedrock.instruction.syntax import SyntaxPlace
from bedrock.key.bit_range import BitRange
from bedrock.key.keys import Keys
from bedrock.key.name import Name
from bedrock.key.pattern import Pattern
from bedrock.key.slot import Slot
from bedrock.key.space import KeySpace
from bedrock.local_name import LocalName
from bedrock.ref import Ref
from bedrock.value_set import ValueRange, ValueSet

FIELD_KINDS: dict[str, type[Operand]] = {
    "register": RegisterOperand,
    "register_pair": RegisterPairOperand,
    "size": SizeOperand,
    "table": TableOperand,
    "immediate": ImmediateOperand,
    "relative_target": RelativeTargetOperand,
    "ea": EaOperand,
}
PAYLOAD_KINDS: dict[str, type[Operand]] = {
    "immediate": ImmediateOperand,
    "table": TableOperand,
    "relative_target": RelativeTargetOperand,
    "control_register": ControlRegisterOperand,
    "displacement": DisplacementOperand,
}
# Kinds whose width is the field's in a field and bits in a payload.
_SIZED = (ImmediateOperand, TableOperand, RelativeTargetOperand)


def _kind_of(value: Any, kinds: dict[str, type[Operand]], place: str, info: ValidationInfo) -> Operand:
    if isinstance(value, tuple(kinds.values())):
        return value
    kind = value.get("kind") if isinstance(value, dict) else None
    if kind not in kinds:
        raise ValueError(f"{place} operand has kind {', '.join(kinds)}, not {kind!r}")
    return kinds[kind].model_validate(value, context=info.context)


def _field_operand(value: Any, info: ValidationInfo) -> Operand:
    """An operand carried in an encoding field. A sized kind takes its width from the field."""
    operand = _kind_of(value, FIELD_KINDS, "an encoding field", info)
    if isinstance(operand, _SIZED) and operand.bits is not None:
        raise ValueError(f"{operand.name}: an encoded {operand.kind} takes its width from the field, not bits")
    return operand


def _payload_operand(value: Any, info: ValidationInfo) -> Operand:
    """An operand that follows the opcode space. A sized kind states its width in bits."""
    operand = _kind_of(value, PAYLOAD_KINDS, "a payload", info)
    if isinstance(operand, _SIZED) and operand.bits is None:
        raise ValueError(f"{operand.name}: a payload {operand.kind} needs bits")
    return operand


def _fixed_operand(value: Any, info: ValidationInfo) -> Operand:
    """An operand the form fixes or builds: a value, a size, a register, an address or the next instruction."""
    if isinstance(value, (FixedOperandMixin, AddressOperand)):
        return value  # type: ignore[return-value]
    if not isinstance(value, dict):
        raise ValueError("an implicit operand is a map")
    if value.get("kind") == "address":
        return AddressOperand.model_validate(value, context=info.context)
    if value.get("kind") == "next_instruction":
        return NextInstructionOperand.model_validate(value, context=info.context)
    if "value" in value:
        return FixedImmediateOperand.model_validate(value, context=info.context)
    if "size" in value:
        return FixedSizeOperand.model_validate(value, context=info.context)
    if "register" in value:
        return FixedRegisterOperand.model_validate(value, context=info.context)
    raise ValueError("an implicit operand has a register, a value, a size, or kind address or next_instruction")


def _named(entries: Any) -> Any:
    """payload and implicit are maps from operand name to operand; the name moves into the operand."""
    if not isinstance(entries, dict):
        return entries
    return {name: {**body, "name": name} if isinstance(body, dict) else body for name, body in entries.items()}


class OverlapRule(StrEnum):
    """Manual Restrictions, Operand overlap: what an encoding whose two operands name the same thing does."""

    ILLEGAL_INSTRUCTION = "illegal_instruction"


class Overlap(BaseModel):
    model_config = ConfigDict(extra="forbid", arbitrary_types_allowed=True)

    operands: list[LocalName[Operand]] = Field(min_length=2, max_length=2)
    rule: OverlapRule


class Form(BaseModel):
    model_config = ConfigDict(extra="forbid", arbitrary_types_allowed=True)

    opcode_space: OpcodeSpaceClass
    encoding: BitPatternField
    fields: Collection[Keys[Name, BitRange], Annotated[Operand, PlainValidator(_field_operand)]] = Collection((), ())
    payload: Collection[Keys[Name, Slot], Annotated[Operand, PlainValidator(_payload_operand)]] = Collection((), ())
    implicit: Collection[Name, Annotated[Operand, PlainValidator(_fixed_operand)]] = Collection((), ())
    syntax_order: list[str]
    overlaps: list[Overlap] = []
    required_cpuid: list[Ref[CpuidField]] = []

    @model_validator(mode="before")
    @classmethod
    def _names_from_maps(cls, data: Any) -> Any:
        if isinstance(data, dict):
            data = {**data}
            for key in ("payload", "implicit"):
                if key in data:
                    data[key] = _named(data[key])
        return data

    def operands(self) -> Iterator[Operand]:
        yield from self.fields
        yield from self.payload
        yield from self.implicit

    def operand(self, name: str) -> Operand | None:
        return next((operand for operand in self.operands() if operand.name == name), None)

    def _bind(self, name: LocalName[Operand], kinds: tuple[type[Operand], ...], what: str) -> Operand:
        target = self.operand(name.name)
        if not isinstance(target, kinds):
            raise ValueError(f"{name.name} is not {what}")
        name.bind(target)
        return target

    @model_validator(mode="after")
    def _check(self) -> Form:
        check_encoding(self.opcode_space, self.encoding)

        letters = {letter for letter, _ in self.fields.labelled()}
        if letters != self.encoding.letters:
            raise ValueError(
                f"encoding letters {sorted(self.encoding.letters)} do not match field letters {sorted(letters)}"
            )
        names: KeySpace[Name] = KeySpace("operand names")
        for operand in self.operands():
            try:
                names.add(Name(operand.name), operand.name)
            except LoadError as error:
                raise ValueError(str(error)) from None

        sizes = [o for o in self.operands() if isinstance(o, (SizeOperand, FixedSizeOperand))]
        if len(sizes) > 1:
            raise ValueError(f"a form has at most one operation size, found {[o.name for o in sizes]}")

        for operand in self.operands():
            width = getattr(operand, "width", None)
            if isinstance(width, LocalName) and isinstance(operand, EaOperand):
                # A memory value as wide as a register operand: a register pair (LDP) or a predicate image (PMOV).
                self._bind(
                    width,
                    (SizeOperand, FixedSizeOperand, RegisterOperand, RegisterPairOperand),
                    f"a size or register operand (width of {operand.name})",
                )
            elif isinstance(width, LocalName):
                self._bind(width, (SizeOperand, FixedSizeOperand), f"a size operand (width of {operand.name})")
            if isinstance(operand, AddressOperand):
                for slot in (operand.base, operand.stride, operand.index):
                    if slot is not None:
                        self._bind(slot, (RegisterOperand,), f"a register operand (part of {operand.name})")
                if operand.displacement is not None:
                    self._bind(operand.displacement, (DisplacementOperand,), f"a displacement (part of {operand.name})")
        for overlap in self.overlaps:
            for name in overlap.operands:
                self._bind(name, (Operand,), "an operand of this form")
        return self

    def check_syntax(self, where: str) -> None:
        """syntax_order lists the operands written in the operand list, except those written inside an address.

        Needs resolved references: a table operand's place comes from its table.
        """
        parts = {part.name for o in self.operands() if isinstance(o, AddressOperand) for part in o.parts}
        listed = [o.name for o in self.operands() if o.syntax_place is SyntaxPlace.LIST and o.name not in parts]
        if sorted(listed) != sorted(self.syntax_order):
            raise LoadError(
                f"{where}: syntax_order {self.syntax_order} must list exactly the operands {sorted(listed)}"
            )

    def opcode_key(self, where: str) -> Pattern:
        """The key in the opcode space, with the values each field allows. Needs resolved references."""
        allowed: dict[str, frozenset[int]] = {}
        for letter, operand in self.fields.labelled():
            width = self.encoding.run(letter).width
            table: dict[str, int] | None = None
            if isinstance(operand, (RegisterOperand, RegisterPairOperand)):
                _check_register_field(operand, letter, width, where)
            if isinstance(operand, EaOperand):
                _check_ea_field(operand, letter, width, where)
            if isinstance(operand, (SizeOperand, TableOperand)):
                source = operand.table.get()
                if source.width > width:
                    raise LoadError(f"{where}: field {letter} is {width} bits; {source.path} needs {source.width}")
                table = source.values
            if isinstance(operand, ValueConstraintMixin):
                values = _constrained_values(operand, table, width, operand.name, where)
                if values is not None:
                    allowed[letter] = values
        return Pattern(self.encoding, allowed)


def _check_register_field(operand: RegisterOperand | RegisterPairOperand, letter: str, width: int, where: str) -> None:
    pairs = isinstance(operand, RegisterPairOperand)
    for register in operand.group.get().members:
        if register.encoding is None:
            continue
        value = register.encoding // 2 if pairs else register.encoding
        if value >= 1 << width:
            raise LoadError(
                f"{where}: field {letter} ({operand.name}) is {width} bits; "
                f"{register.name} encodes as {register.encoding}"
            )


def _check_ea_field(operand: EaOperand, letter: str, width: int, where: str) -> None:
    profile = operand.profile.get()
    if width != COMPACT_BITS:
        raise LoadError(f"{where}: field {letter} ({operand.name}) is {width} bits; EA fields are {COMPACT_BITS}")
    for excluded in operand.exclude:
        if excluded.get() not in profile.forms:
            raise LoadError(f"{where}: {operand.name} excludes {excluded.path}, which is not in {profile.path}")


def _value_set(items: ValueSet, table: dict[str, int] | None, name: str, where: str) -> set[int]:
    values: set[int] = set()
    for item in items:
        if isinstance(item, ValueRange):
            values.update(range(item.start, item.end + 1))
        elif table is None:
            raise LoadError(f"{where}: {name} has no value table, so it names values only by range")
        elif item in table:
            values.add(table[item])
        else:
            raise LoadError(f"{where}: {name} names {item}, which is not in its table")
    return values


def _constrained_values(
    operand: ValueConstraintMixin, table: dict[str, int] | None, width: int, name: str, where: str
) -> frozenset[int] | None:
    """The field values an encoding takes: a table's values or the whole field, narrowed by allowed or excluded."""
    if operand.allowed is not None:
        return frozenset(_value_set(operand.allowed, table, name, where))
    values = set(table.values()) if table is not None else None
    if operand.excluded is not None:
        values = (values if values is not None else set(range(1 << width))) - _value_set(
            operand.excluded, table, name, where
        )
    return frozenset(values) if values is not None else None
