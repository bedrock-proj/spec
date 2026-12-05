"""Form byte-layout, framing, and encoded-length computations (D7, U-111, U-201)."""

from __future__ import annotations

from collections.abc import Iterable, Mapping

from pydantic import BaseModel, ConfigDict, Field

from bedrock.declaration.error import LoadError
from bedrock.declaration.key.pattern import Pattern
from bedrock.opcode_space import OpcodeSpace, Space
from bedrock.size import BYTE


class VariantLength(BaseModel):
    """Decoded fixed opcode and appended payload byte lengths for one instruction variant."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    opcode_bytes: int = Field(gt=0)
    payload_bytes: int = Field(ge=0)
    total_fixed_bytes: int = Field(gt=0)
    max_total_bytes: int = Field(gt=0)


class FormLengthBounds(BaseModel):
    """Minimum and maximum instruction byte lengths across all variants of a form."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    min_bytes: int = Field(gt=0)
    max_bytes: int = Field(gt=0)
    lengths: tuple[VariantLength, ...] = Field(min_length=1)


def measure_variant(
    opcode_space: OpcodeSpace,
    space: Space,
    encoding: Pattern,
    bits: Mapping[str, int],
    *,
    max_ea_extra_bytes: int = 0,
    where: str,
) -> VariantLength:
    """Compute byte lengths and verify payload alignment against `opcode_space` and `space`."""
    opcode_space.check_encoding(space, encoding, where)
    payload_bits = sum(bits.values())
    if payload_bits % BYTE != 0:
        raise LoadError(f"{where}: payload bit count ({payload_bits}) must be a whole number of bytes")
    opcode_bytes = space.bytes
    payload_bytes = payload_bits // BYTE
    total_fixed = opcode_bytes + payload_bytes
    max_total = total_fixed + max_ea_extra_bytes
    max_allowed = opcode_space.max_length
    if max_total > max_allowed and opcode_space.length is not None and space.framing == opcode_space.header(space):
        raise LoadError(
            f"{where}: maximum encoded length {max_total} bytes exceeds opcode framing max {max_allowed} bytes"
        )
    return VariantLength(
        opcode_bytes=opcode_bytes,
        payload_bytes=payload_bytes,
        total_fixed_bytes=total_fixed,
        max_total_bytes=max_total,
    )


def measure_form(lengths: Iterable[VariantLength]) -> FormLengthBounds:
    """Summarize minimum and maximum byte bounds across a form's measured variants."""
    measured = tuple(lengths)
    if not measured:
        raise ValueError("cannot compute FormLengthBounds for empty variant list")
    return FormLengthBounds(
        min_bytes=min(item.total_fixed_bytes for item in measured),
        max_bytes=max(item.max_total_bytes for item in measured),
        lengths=measured,
    )
