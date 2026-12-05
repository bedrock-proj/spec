"""Extended EA descriptor form (`kind: extended`, D5)."""

from __future__ import annotations

from typing import Literal, Self

from pydantic import field_validator, model_validator

from bedrock.declaration.key import Pattern
from bedrock.ea.address import Address
from bedrock.ea.form import Form, parse_pattern
from bedrock.size import BYTE


class ExtendedForm(Form):
    """Multi-byte extended EA descriptor following an EXT escape."""

    kind: Literal["extended"]
    encoding: Pattern
    address: Address

    @field_validator("encoding", mode="before")
    @classmethod
    def _parse_encoding(cls, raw: object) -> Pattern:
        return parse_pattern(raw)

    @model_validator(mode="after")
    def _validate_descriptor(self) -> Self:
        if self.encoding.width % BYTE != 0:
            raise ValueError(f"descriptor {self.encoding.bits!r} must be a whole number of bytes")
        if self.encoding.letters != set(self.fields):
            raise ValueError(
                f"descriptor letters {sorted(self.encoding.letters)} do not match fields {sorted(self.fields)}"
            )
        for letter in self.encoding.letters:
            self.encoding.single_run(letter)
        self.address.bind_fields(self.register_fields())
        return self

    def bit_patterns(self) -> tuple[Pattern, ...]:
        return (self.encoding,)

    def memory_address(self) -> Address:
        return self.address

    def descriptor_length(self) -> int:
        return self.encoding.width // BYTE

    def notations(self, address_bits: int) -> tuple[str, ...]:
        return (self.address.notation("displacement"),)

    def descriptor_byte_strings(self) -> tuple[str, ...]:
        """Split the extended descriptor pattern into 8-bit byte strings."""
        bits = self.encoding.bits
        return tuple(bits[start : start + BYTE] for start in range(0, len(bits), BYTE))
