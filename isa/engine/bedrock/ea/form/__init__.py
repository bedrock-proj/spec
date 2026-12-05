"""Abstract EA `Form` and form field declarations (`RegisterField`, `SizeField`, D5, D6)."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Annotated, ClassVar, Literal, Self

from pydantic import BaseModel, ConfigDict, PlainValidator, model_validator

from bedrock.declaration.entity import Entity
from bedrock.declaration.error import LoadError
from bedrock.declaration.key.pattern import Pattern
from bedrock.declaration.reference import Ref
from bedrock.declaration.value_set import ValueSet, constrain_values
from bedrock.ea.address import Address, RegisterField, Update
from bedrock.role import Role
from bedrock.size import Size, SizeSet


@dataclass(frozen=True)
class EaFlowData:
    """Pure term structure for `\\BedrockEaFlow` (Contract 2)."""

    is_immediate: bool
    is_absolute: bool
    base_label: str | None
    base_update: Update | None
    has_displacement: bool
    index_label: str | None
    index_update: Update | None
    yields_value: bool


class SizeField(BaseModel):
    """EA compact encoding bit field selecting the appended payload `Size`."""

    model_config = ConfigDict(extra="forbid", arbitrary_types_allowed=True)

    name: str
    kind: Literal["size"]
    table: Ref[SizeSet]
    allowed: ValueSet | None = None
    excluded: ValueSet | None = None

    @model_validator(mode="after")
    def _exclusive_constraints(self) -> Self:
        if self.allowed is not None and self.excluded is not None:
            raise ValueError(f"size field {self.name!r} cannot specify both allowed and excluded")
        return self

    def field_values(self, letter: str, width: int, where: str) -> frozenset[int] | None:
        size_set = self.table.target
        return constrain_values(
            size_set.values,
            width,
            allowed=self.allowed,
            excluded=self.excluded,
            what=f"{where}: field {letter} ({self.name})",
        )

    def check_width(self, letter: str, width: int, where: str) -> None:
        size_set = self.table.target
        if size_set.width > width:
            raise LoadError(f"{where}: field {letter} is {width} bits, {size_set.path} needs {size_set.width}")
        self.field_values(letter, width, where)

    def sizes(self, letter: str, width: int, where: str) -> tuple[tuple[int, Size], ...]:
        """Return `(encoding_value, Size)` pairs allowed by this field in table order."""
        values = self.field_values(letter, width, where)
        return tuple(
            (row.value, row.size.target) for row in self.table.target.rows if values is None or row.value in values
        )


def parse_pattern(raw: object) -> Pattern:
    """Coerce a raw encoding string into a `Pattern`."""
    if isinstance(raw, Pattern):
        return raw
    if isinstance(raw, str):
        return Pattern(raw)
    raise ValueError(f"encoding must be a pattern string, got {type(raw).__name__}")


def _parse_ea_field(raw: object) -> RegisterField | SizeField:
    if isinstance(raw, (RegisterField, SizeField)):
        return raw
    if not isinstance(raw, dict):
        raise ValueError(f"EA field must be a mapping, got {type(raw).__name__}")
    if raw.get("kind") == "size":
        return SizeField.model_validate(raw)
    return RegisterField.model_validate(raw)


EaField = Annotated[RegisterField | SizeField, PlainValidator(_parse_ea_field)]


class Form(Entity):
    """Abstract EA addressing/immediate/escape form."""

    title: str
    kind: str
    fields: dict[str, EaField] = {}
    role: Role | None = None

    YIELDS_VALUE: ClassVar[bool] = False

    def __new__(cls, *args: object, **kwargs: object) -> Self:
        if cls is Form:
            raise TypeError("Form is abstract and must be subclassed")
        return super().__new__(cls)

    @property
    def is_architectural_name(self) -> bool:
        return True

    def register_fields(self) -> Mapping[str, RegisterField]:
        return {letter: field for letter, field in self.fields.items() if isinstance(field, RegisterField)}

    def bit_patterns(self) -> tuple[Pattern, ...]:
        return ()

    def memory_address(self) -> Address | None:
        return None

    def escape_lengths(self) -> frozenset[int]:
        return frozenset()

    def descriptor_length(self) -> int | None:
        return None

    def notations(self, address_bits: int) -> tuple[str, ...]:
        raise NotImplementedError

    def unique_notations(self, address_bits: int) -> tuple[str, ...]:
        """Deduplicated assembler notations ordered as declared."""
        return tuple(dict.fromkeys(self.notations(address_bits)))

    def payload_names(self, address_bits: int) -> tuple[str, ...]:
        """Names of appended payload operands for this form, if any."""
        return ()

    def encoding_rows(self, address_bits: int) -> tuple[tuple[str, str], ...]:
        """Return `(row_label, bit_pattern_bits)` rows for compact/descriptor encoding diagrams."""
        patterns = self.bit_patterns()
        return tuple(("", pattern.bits) for pattern in patterns)

    def flow_data(self, address_bits: int) -> EaFlowData:
        """Return pure flow structure for `\\BedrockEaFlow` without presentation strings."""
        addr = self.memory_address()
        if addr is None:
            return EaFlowData(
                is_immediate=True,
                is_absolute=False,
                base_label=None,
                base_update=None,
                has_displacement=False,
                index_label=None,
                index_update=None,
                yields_value=self.YIELDS_VALUE,
            )
        if self.role is Role.ABSOLUTE:
            return EaFlowData(
                is_immediate=False,
                is_absolute=True,
                base_label=None,
                base_update=None,
                has_displacement=False,
                index_label=None,
                index_update=None,
                yields_value=False,
            )
        return EaFlowData(
            is_immediate=False,
            is_absolute=False,
            base_label=Address.register_label(addr.base) if addr.base is not None else None,
            base_update=addr.base.update if addr.base is not None else None,
            has_displacement=bool(self.payload_names(address_bits)) or self.descriptor_length() is not None,
            index_label=Address.register_label(addr.index) if addr.index is not None else None,
            index_update=addr.index.update if addr.index is not None else None,
            yields_value=False,
        )
