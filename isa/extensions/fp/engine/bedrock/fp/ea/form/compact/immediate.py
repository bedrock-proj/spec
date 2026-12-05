"""Floating-point immediate EA form and payload (`FloatImmediateForm`, D5)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import ClassVar, Literal, Self

from pydantic import model_validator

from bedrock.declaration.error import LoadError
from bedrock.ea.form.compact import CompactForm, CompactVariant
from bedrock.fp.size import FloatFormat, FloatSizeMixin
from bedrock.size import Size

FORMAT_LETTER: dict[FloatFormat, str] = {
    FloatFormat.BINARY16: "h",
    FloatFormat.BINARY32: "s",
    FloatFormat.BINARY64: "d",
}


@dataclass(frozen=True)
class FloatPayload:
    """Floating-point immediate payload carrying its IEEE interchange `FloatFormat`."""

    bits: int
    format: FloatFormat
    size: Size
    signed: bool = False


class FloatImmediateForm(CompactForm[CompactVariant, FloatPayload]):
    """Compact EA form (`kind: float_immediate`) carrying an S/D floating-point immediate."""

    YIELDS_VALUE: ClassVar[bool] = True

    kind: Literal["float_immediate"] = "float_immediate"

    @model_validator(mode="after")
    def _require_size_in_all_variants(self) -> Self:
        if not self.every_variant_sized():
            raise ValueError(f"float_immediate form {self.name!r} requires a size field in every variant")
        return self

    def payload(self, size: Size, address_bits: int) -> FloatPayload:
        if not isinstance(size, FloatSizeMixin) or size.format is None:
            raise LoadError(f"{self.path}: size {size.path} has no floating-point format")
        return FloatPayload(bits=size.format.bits, format=size.format, size=size)

    def payload_name(self, payload: FloatPayload) -> str:
        return f"imm{FORMAT_LETTER[payload.format]}f"

    def notation(self, variant: CompactVariant, payload: str | None) -> str:
        assert payload is not None
        return payload
