"""Abstract `Operand`, `Lookup`, width/addressing mixins, and binding helpers (D5)."""

from __future__ import annotations

from abc import abstractmethod
from collections.abc import Mapping
from collections.abc import Set as AbstractSet
from dataclasses import dataclass
from enum import StrEnum
from typing import Annotated, Any, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, PlainValidator, model_validator

from bedrock.declaration.error import LoadError
from bedrock.declaration.path import Path
from bedrock.declaration.reference import Ref
from bedrock.declaration.value_set import ValueSet, constrain_values
from bedrock.register.group import RegisterGroup
from bedrock.register.width import WidthRule
from bedrock.size import BYTE, Size


@dataclass(frozen=True)
class OperandConstraint:
    """Declared inclusion/exclusion constraint rendered in a form's Restrictions block."""

    name: str
    relation: Literal["allows", "excludes"]
    values: tuple[str, ...]


def format_value_set_items(values: ValueSet) -> tuple[str, ...]:
    """Format `ValueSet` entries, collapsing contiguous integer runs of 3+ into `start..end`."""
    items = values.values()
    result: list[str] = []
    idx = 0
    while idx < len(items):
        current = items[idx]
        if isinstance(current, int):
            end = idx
            prev = current
            while end + 1 < len(items) and isinstance(nxt := items[end + 1], int) and nxt == prev + 1:
                prev = nxt
                end += 1
            if end - idx >= 2:
                result.append(f"{current:#x}..{prev:#x}")
                idx = end + 1
                continue
        result.append(str(current))
        idx += 1
    return tuple(result)


def value_set_constraint(
    name: str,
    allowed: ValueSet | None,
    excluded: ValueSet | None,
) -> OperandConstraint | None:
    """Build an `OperandConstraint` from optional `allowed`/`excluded` `ValueSet`s."""
    if allowed is not None:
        return OperandConstraint(name=name, relation="allows", values=format_value_set_items(allowed))
    if excluded is not None:
        return OperandConstraint(name=name, relation="excludes", values=format_value_set_items(excluded))
    return None


class Place(StrEnum):
    """Where an operand lives inside an instruction form."""

    FIELD = "field"
    PAYLOAD = "payload"
    FIXED = "fixed"


class ScaleBytes(BaseModel):
    """Fixed byte scaling factor for operand addressing."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    bytes: int = Field(gt=0)


class ScaleGroup(BaseModel):
    """Register-group-driven scaling for operand addressing."""

    model_config = ConfigDict(frozen=True, extra="forbid", arbitrary_types_allowed=True)

    group: Ref[RegisterGroup]


def _parse_width(raw: object) -> Ref[Size] | str:
    if isinstance(raw, Ref):
        return raw
    if isinstance(raw, str):
        if "/" in raw or "#" in raw:
            return Ref[Size](Path.parse(raw), Size)
        return raw
    raise ValueError(f"operand width must be a Size reference or operand name, got {type(raw).__name__}")


type Scale = ScaleBytes | ScaleGroup
type Width = Annotated[Ref[Size] | str, PlainValidator(_parse_width)]


class Operand(BaseModel):
    """Abstract base class for every instruction operand kind (`fields`, `payload`, `fixed`)."""

    model_config = ConfigDict(extra="forbid", arbitrary_types_allowed=True)

    name: str = Field(min_length=1)
    kind: str = Field(min_length=1)
    place: Place = Place.FIELD
    letter: str | None = None

    def check_encoding_width(self, encoding_bits: int, where: str) -> None:
        """Verify encoding bit-field width compatibility; subclasses override when constrained."""
        if encoding_bits <= 0:
            raise LoadError(f"{where}: encoding field must have positive bit width")

    def check_payload_bits(self, bits: int, where: str) -> None:
        """Verify appended payload bit-width compatibility; subclasses override when constrained."""
        if bits <= 0:
            raise LoadError(f"{where}: payload bit width must be positive, got {bits}")

    def allowed_encodings(self, encoding_bits: int, where: str) -> frozenset[int] | None:
        """Return restricted integer values for this encoding field, or `None` when unconstrained."""
        return None

    def bind_in_form(self, operands: Mapping[str, Operand]) -> None:
        """Bind the names of sibling operands in the same `InstructionForm`; subclasses naming siblings override."""
        return None

    def operand_width(self, size_bits: int | None) -> int | WidthRule | None:
        """Width contributed when another operand references this operand as `width:`."""
        return None

    def scale_group(self) -> Ref[RegisterGroup] | None:
        """Register group governing implementation-defined scale when referenced as `width:`."""
        return None

    def payload_notation(self, bits: int) -> str:
        """Architectural payload placeholder name (e.g., `imm32s`) for a `bits`-wide payload."""
        return self.name

    def notation(self, bits: int | None) -> str:
        """Architectural syntax token for this operand at bit width `bits`."""
        return self.payload_notation(bits) if bits is not None else self.name

    def written(self, widths: Mapping[str, int], payload_names: AbstractSet[str]) -> str:
        """Assembler syntax spelling (wrapped in `<...>` when encoded in the payload)."""
        text = self.notation(widths.get(self.name))
        return f"<{text}>" if self.name in payload_names else text

    def constraint_data(self) -> OperandConstraint | None:
        """Restriction entry for documentation, if any constraint restricts this operand."""
        return None

    def is_relative(self) -> bool:
        """Return True when this operand encodes a PC-relative offset."""
        return False

    def value_signed(self) -> bool:
        """Return True when encoded bits sign-extend rather than zero-extend."""
        return False


class Lookup(Operand):
    """Shared constraint base (`allowed` / `excluded`) for table- and size-backed operands."""

    allowed: ValueSet | None = None
    excluded: ValueSet | None = None

    @model_validator(mode="after")
    def _exclusive_constraints(self) -> Self:
        if self.allowed is not None and self.excluded is not None:
            raise ValueError("cannot specify both allowed and excluded")
        return self

    def resolve_values(
        self,
        table_values: Mapping[str, int],
        table_width: int,
        *,
        encoding_bits: int | None,
        where: str,
    ) -> frozenset[int] | None:
        """Resolve allowed integer encodings and verify bit width when `encoding_bits` is known."""
        effective_bits = table_width
        if encoding_bits is not None:
            if table_width > encoding_bits and self.allowed is None:
                raise LoadError(f"{where}: field is {encoding_bits} bits, table needs {table_width}")
            effective_bits = encoding_bits
        values = constrain_values(
            table_values,
            effective_bits,
            allowed=self.allowed,
            excluded=self.excluded,
            what=where,
        )
        if encoding_bits is not None and values is not None:
            limit = 1 << encoding_bits
            out_of_range = sorted(v for v in values if v < 0 or v >= limit)
            if out_of_range:
                raise LoadError(f"{where}: values {out_of_range} do not fit in {encoding_bits} bits")
        return values

    @abstractmethod
    def _table_values_and_width(self) -> tuple[Mapping[str, int], int]: ...

    def check_encoding_width(self, encoding_bits: int, where: str) -> None:
        """Verify table minimum width and constraint fit against `encoding_bits`."""
        values, width = self._table_values_and_width()
        self.resolve_values(values, width, encoding_bits=encoding_bits, where=where)

    def allowed_encodings(self, encoding_bits: int, where: str) -> frozenset[int] | None:
        """Return restricted integer values for this table-backed encoding field."""
        if self.allowed is None and self.excluded is None:
            return None
        values, width = self._table_values_and_width()
        return self.resolve_values(values, width, encoding_bits=encoding_bits, where=where)

    def constraint_data(self) -> OperandConstraint | None:
        """Restriction entry for documentation when `allowed` or `excluded` restricts this operand."""
        return value_set_constraint(self.name, self.allowed, self.excluded)


class WidthMixin(BaseModel):
    """Mixin for operands carrying an explicit or operand-referenced value width."""

    width: Width | None = None

    def resolve_value_bits(
        self,
        form_operands: Mapping[str, Operand],
        size_bits: int | None,
        where: str,
    ) -> int | WidthRule | None:
        """Resolve the operand's interpretation bit width or `WidthRule` under `size_bits`."""
        if self.width is None:
            return None
        if isinstance(self.width, Ref):
            return self.width.target.bits
        target = form_operands.get(self.width)
        if target is None:
            raise LoadError(f"{where}: operand references unknown width operand {self.width!r}")
        return target.operand_width(size_bits)

    def resolve_scale(
        self,
        form_operands: Mapping[str, Operand],
        size_bits: int | None,
        where: str,
    ) -> Scale:
        """Resolve the scaled-index multiplier (`ScaleBytes` or `ScaleGroup`, U-285)."""
        bits = self.resolve_value_bits(form_operands, size_bits, where)
        if isinstance(bits, int):
            return ScaleBytes(bytes=bits // BYTE)
        if isinstance(bits, WidthRule) and isinstance(self.width, str):
            grp = form_operands[self.width].scale_group()
            if grp is not None:
                return ScaleGroup(group=grp)
        owner = getattr(self, "name", "operand")
        raise LoadError(f"{where}: {owner} has no width for index scale")


class AddressingMixin(BaseModel):
    """Mixin for register operands used directly as a memory address."""

    role: Literal["address"] | None = None


def bind_operand_name(
    name: str,
    raw: object,
    *,
    place: Place,
    letter: str | None = None,
) -> dict[str, Any]:
    """Attach normalized `name`, `place`, and optional encoding `letter` to an operand mapping."""
    if not isinstance(raw, Mapping):
        raise ValueError(f"operand {name!r} must be a mapping, got {type(raw).__name__}")
    data: dict[str, Any] = dict(raw)
    if "name" in data and data["name"] != name and letter is None:
        raise ValueError(f"operand key {name!r} conflicts with declared name {data['name']!r}")
    data.setdefault("name", name)
    data["place"] = place
    data["letter"] = letter
    return data
