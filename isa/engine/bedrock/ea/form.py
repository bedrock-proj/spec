"""EA forms. A form groups encodings of one shape that differ only in their payload width."""

from __future__ import annotations

from enum import StrEnum
from typing import Literal, Self, TypeVar

from pydantic import BaseModel, ConfigDict, Field, model_validator

from bedrock.bits import BitPatternField
from bedrock.collection import Collection
from bedrock.ea.address import Address
from bedrock.entity import Entity
from bedrock.key.bit_range import BitRange
from bedrock.ref import Ref
from bedrock.register.group import RegisterGroup

COMPACT_BITS = 7


class PayloadRole(StrEnum):
    DISPLACEMENT = "displacement"
    ABSOLUTE = "absolute"
    IMMEDIATE = "immediate"


class EaField(BaseModel):
    """A register field of an EA encoding."""

    model_config = ConfigDict(extra="forbid")

    name: str
    group: Ref[RegisterGroup]


class Payload(BaseModel):
    """An integer payload appended after the opcode space. A payload name without s in the manual is unsigned."""

    model_config = ConfigDict(extra="forbid")

    bits: int = Field(gt=0)
    signed: bool


P = TypeVar("P", bound=BaseModel)


class Variant[P: BaseModel](BaseModel):
    """One compact encoding of the form and the payload of type P it appends, if any."""

    model_config = ConfigDict(extra="forbid")

    encoding: BitPatternField
    payload: P | None = None


class EaForm(Entity):
    description: str
    fields: Collection[BitRange, EaField] = Collection((), ())

    def patterns(self) -> list[BitPatternField]:
        raise NotImplementedError

    @model_validator(mode="after")
    def _letters(self) -> Self:
        letters = {letter for letter, _ in self.fields.labelled()}
        for pattern in self.patterns():
            if pattern.letters != letters:
                raise ValueError(
                    f"encoding {pattern.text} letters {sorted(pattern.letters)} do not match fields {sorted(letters)}"
                )
        return self


class CompactForm(EaForm):
    """A form selected by the seven-bit compact field."""

    variants: list[Variant[Payload]] = Field(min_length=1)

    def patterns(self) -> list[BitPatternField]:
        return [variant.encoding for variant in self.variants]

    @model_validator(mode="after")
    def _compact(self) -> Self:
        for variant in self.variants:
            if variant.encoding.width != COMPACT_BITS:
                raise ValueError(f"compact encoding {variant.encoding.text} is not {COMPACT_BITS} bits")
        return self


class MemoryForm(CompactForm):
    """A compact memory operand. role is what the payload holds: a displacement, or the absolute address."""

    kind: Literal["memory"]
    address: Address
    role: Literal[PayloadRole.DISPLACEMENT, PayloadRole.ABSOLUTE] = PayloadRole.DISPLACEMENT

    @model_validator(mode="after")
    def _address(self) -> Self:
        missing = self.address.letters() - {letter for letter, _ in self.fields.labelled()}
        if missing:
            raise ValueError(f"address names fields {sorted(missing)} the form does not have")
        if self.role is PayloadRole.ABSOLUTE and (self.address.base or self.address.index):
            raise ValueError("an absolute form has no base or index")
        return self


class ImmediateForm(CompactForm):
    """A compact immediate operand; the payload is the value."""

    kind: Literal["immediate"]

    @model_validator(mode="after")
    def _payload(self) -> Self:
        if any(variant.payload is None for variant in self.variants):
            raise ValueError("every immediate encoding has a payload")
        return self


class EscapeVariant(Variant[Payload]):
    """An EXT encoding: the extended descriptor bytes that follow it, then its displacement payload."""

    descriptor_bytes: int = Field(gt=0)


class EscapeForm(CompactForm):
    """The compact EXT escape. An extended form follows it."""

    kind: Literal["escape"]
    variants: list[EscapeVariant] = Field(min_length=1)


class ExtendedForm(EaForm):
    """An extended descriptor form. Its length is the descriptor length; the escape decides the displacement."""

    kind: Literal["extended"]
    encoding: BitPatternField
    address: Address

    def patterns(self) -> list[BitPatternField]:
        return [self.encoding]

    @model_validator(mode="after")
    def _descriptor(self) -> Self:
        if self.encoding.width % 8:
            raise ValueError(f"descriptor {self.encoding.text} is not whole bytes")
        missing = self.address.letters() - {letter for letter, _ in self.fields.labelled()}
        if missing:
            raise ValueError(f"address names fields {sorted(missing)} the form does not have")
        return self


FORM_KINDS: dict[str, type[EaForm]] = {
    "memory": MemoryForm,
    "immediate": ImmediateForm,
    "escape": EscapeForm,
    "extended": ExtendedForm,
}
