"""Abstract compact EA forms and payload models (`CompactForm`, `IntegerCompactForm`, D5, Q9)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Protocol, Self

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from bedrock.declaration.key import Pattern
from bedrock.ea.form import Form, SizeField, parse_pattern
from bedrock.size import Size


class EaPayload(Protocol):
    """Payload appended after a compact EA form."""

    @property
    def bits(self) -> int: ...

    @property
    def signed(self) -> bool: ...


@dataclass(frozen=True)
class IntegerPayload:
    """Integer displacement, absolute address, or immediate payload sized against `address_bits` (Q9)."""

    bits: int
    address_bits: int

    @property
    def signed(self) -> bool:
        return self.bits < self.address_bits

    def notation(self, prefix: str) -> str:
        return f"{prefix}{self.bits}{'s' if self.signed else ''}"


class CompactVariant(BaseModel):
    """One compact bit-pattern encoding of a `CompactForm`."""

    model_config = ConfigDict(extra="forbid", arbitrary_types_allowed=True)

    encoding: Pattern

    @field_validator("encoding", mode="before")
    @classmethod
    def _parse_encoding(cls, raw: object) -> Pattern:
        return parse_pattern(raw)


@dataclass(frozen=True)
class CompactEncoding[V, P]:
    """One concrete `(variant, pattern, payload)` entry after expanding any size selector."""

    variant: V
    pattern: Pattern
    payload: P | None


class CompactForm[V: CompactVariant, P: EaPayload](Form):
    """Abstract EA form selected within `Profile.compact_bits`."""

    variants: tuple[V, ...] = Field(min_length=1)

    @model_validator(mode="after")
    def _validate_compact_fields(self) -> Self:
        size_letters = [letter for letter, field in self.fields.items() if isinstance(field, SizeField)]
        if len(size_letters) > 1:
            raise ValueError(f"compact form {self.name!r} can declare at most one size field")
        declared = set(self.fields)
        size_set = set(size_letters)
        required = declared - size_set
        for variant in self.variants:
            letters = variant.encoding.letters
            if not letters <= declared:
                raise ValueError(
                    f"variant {variant.encoding.bits!r} uses undeclared letters {sorted(letters - declared)}"
                )
            if not required <= letters:
                raise ValueError(
                    f"variant {variant.encoding.bits!r} omits required fields {sorted(required - letters)}"
                )
            for letter in letters:
                variant.encoding.single_run(letter)
        return self

    def bit_patterns(self) -> tuple[Pattern, ...]:
        return tuple(variant.encoding for variant in self.variants)

    def size_field(self) -> tuple[str, SizeField] | None:
        return next(((letter, field) for letter, field in self.fields.items() if isinstance(field, SizeField)), None)

    def _variant_size_field(self, variant: V) -> tuple[str, SizeField] | None:
        found = self.size_field()
        return found if found is not None and found[0] in variant.encoding.letters else None

    def every_variant_sized(self) -> bool:
        return all(self._variant_size_field(variant) is not None for variant in self.variants)

    def descriptor_bytes(self, variant: V) -> int:
        return 0

    def escape_lengths(self) -> frozenset[int]:
        return frozenset(self.descriptor_bytes(variant) for variant in self.variants) - {0}

    def payload(self, size: Size, address_bits: int) -> P:
        raise NotImplementedError

    def check_payloads(self, address_bits: int) -> None:
        """Verify every size selected by the form's size field yields a valid payload."""
        for variant in self.variants:
            sized = self._variant_size_field(variant)
            if sized is not None:
                letter, field = sized
                for _, size in field.sizes(letter, variant.encoding.single_run(letter).width, str(self.path)):
                    self.payload(size, address_bits)

    def encodings(self, address_bits: int) -> tuple[CompactEncoding[V, P], ...]:
        """Expand each variant across allowed size-field encodings."""
        out: list[CompactEncoding[V, P]] = []
        for variant in self.variants:
            pattern = variant.encoding
            sized = self._variant_size_field(variant)
            if sized is None:
                out.append(CompactEncoding(variant, pattern, None))
                continue
            letter, field = sized
            width = pattern.single_run(letter).width
            for value, size in field.sizes(letter, width, str(self.path)):
                out.append(
                    CompactEncoding(variant, pattern.with_value(letter, value), self.payload(size, address_bits))
                )
        return tuple(out)

    def key_patterns(self, variant: V) -> tuple[Pattern, ...]:
        """Concrete bit patterns occupied by `variant` in its profile's compact encoding space."""
        sized = self._variant_size_field(variant)
        if sized is None:
            return (variant.encoding,)
        letter, field = sized
        width = variant.encoding.single_run(letter).width
        values = field.field_values(letter, width, str(self.path))
        if values is None:
            return (variant.encoding,)
        return tuple(variant.encoding.with_value(letter, val) for val in sorted(values))

    def payload_name(self, payload: P) -> str:
        raise NotImplementedError

    def notation(self, variant: V, payload: str | None) -> str | None:
        raise NotImplementedError

    def notations(self, address_bits: int) -> tuple[str, ...]:
        items: list[str] = []
        for enc in self.encodings(address_bits):
            rendered = self.notation(enc.variant, self.payload_name(enc.payload) if enc.payload is not None else None)
            if rendered is not None:
                items.append(rendered)
        return tuple(items)

    def payload_names(self, address_bits: int) -> tuple[str, ...]:
        names = [self.payload_name(enc.payload) for enc in self.encodings(address_bits) if enc.payload is not None]
        return tuple(dict.fromkeys(names))

    def encoding_rows(self, address_bits: int) -> tuple[tuple[str, str], ...]:
        encodings = self.encodings(address_bits)
        if len(encodings) == 1:
            return (("", encodings[0].pattern.bits),)
        rows: list[tuple[str, str]] = []
        for enc in encodings:
            label = (
                self.notation(enc.variant, self.payload_name(enc.payload) if enc.payload is not None else None) or ""
            )
            rows.append((label, enc.pattern.bits))
        return tuple(rows)


class IntegerCompactForm[V: CompactVariant](CompactForm[V, IntegerPayload]):
    """Compact EA form whose payload is an `IntegerPayload` sized by a `SizeField`."""

    def prefix(self) -> str:
        raise NotImplementedError

    def payload(self, size: Size, address_bits: int) -> IntegerPayload:
        return IntegerPayload(size.bits, address_bits)

    def payload_name(self, payload: IntegerPayload) -> str:
        return payload.notation(self.prefix())


EaCompactFormAny = CompactForm[Any, Any]
