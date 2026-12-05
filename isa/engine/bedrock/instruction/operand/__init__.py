"""Abstract `Operand`, `Lookup`, width/addressing mixins, and binding helpers (D5)."""

from __future__ import annotations

from collections.abc import Mapping
from enum import StrEnum
from typing import Annotated, Any, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, PlainValidator, model_validator

from bedrock.declaration.error import LoadError
from bedrock.declaration.path import Path
from bedrock.declaration.reference import Ref
from bedrock.declaration.value_set import ValueSet, constrain_values
from bedrock.register.group import RegisterGroup
from bedrock.size import Size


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


class Lookup(BaseModel):
    """Shared constraint mixin (`allowed` / `excluded`) for table- and size-backed operands."""

    model_config = ConfigDict(extra="forbid", arbitrary_types_allowed=True)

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

    def _table_values_and_width(self) -> tuple[Mapping[str, int], int]:
        raise NotImplementedError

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

    def check_in_form(self, operands: Mapping[str, Operand], where: str) -> None:
        """Validate inter-operand relationships inside an `InstructionForm`; subclasses override."""
        return None


class WidthMixin(BaseModel):
    """Mixin for operands carrying an explicit or operand-referenced value width."""

    width: Width | None = None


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
