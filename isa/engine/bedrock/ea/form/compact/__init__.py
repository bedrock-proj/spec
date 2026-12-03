from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Protocol, Self

from pydantic import Field, model_validator

from bedrock.bits import BitPattern
from bedrock.collection.emits_keys import EmittedKey
from bedrock.ea.form import EaForm
from bedrock.ea.form.field import EaSizeField
from bedrock.key.pattern import Pattern
from bedrock.loader.context import LoadContext
from bedrock.size import Size
from bedrock.unit.scope import EaCompactPattern
from bedrock.variant import Variant

# The width of an effective address. A narrower integer payload is sign-extended to it.
ADDRESS_BITS = 64


class EaPayload(Protocol):
    """A payload appended after the opcode space: its width, and whether it is sign-extended to an address."""

    @property
    def bits(self) -> int: ...

    @property
    def signed(self) -> bool: ...


@dataclass(frozen=True)
class Payload:
    """An integer payload appended after the opcode space. A payload narrower than an address is signed; a payload as
    wide as an address is the whole value, and its name has no s (manual 6).
    """

    bits: int

    @property
    def signed(self) -> bool:
        return self.bits < ADDRESS_BITS

    def notation(self, prefix: str) -> str:
        """prefix, the width and s for a signed payload: disp8s, abs64, imm32s."""
        return f"{prefix}{self.bits}{'s' if self.signed else ''}"


class CompactVariant(Variant):
    """One compact encoding of the form. When it holds the form's size field, it appends a payload of the size that the
    field value selects; otherwise it appends none.
    """


@dataclass(frozen=True)
class CompactEncoding[V, P]:
    """A variant with its size field, if it has one, fixed to one value the field takes, and the payload of that
    value.
    """

    variant: V
    pattern: BitPattern
    payload: P | None


class CompactForm[V: CompactVariant, P: EaPayload](EaForm):
    """A form selected by the profile's compact field. Its payload is of type P; a size field gives its size (U-269)."""

    variants: list[V] = Field(min_length=1)

    def bit_patterns(self) -> list[BitPattern]:
        return [variant.encoding for variant in self.variants]

    def size_field(self) -> tuple[str, EaSizeField] | None:
        """The size field and its letter, if the form has one."""
        return next(
            ((letter, field) for letter, field in self.fields.labelled() if isinstance(field, EaSizeField)), None
        )

    def optional_letters(self) -> set[str]:
        """A variant without the size field appends no payload."""
        found = self.size_field()
        return {found[0]} if found is not None else set()

    def _sized(self, variant: V) -> tuple[str, EaSizeField] | None:
        found = self.size_field()
        return found if found is not None and found[0] in variant.encoding.letters else None

    def every_variant_sized(self) -> bool:
        return all(self._sized(variant) is not None for variant in self.variants)

    def descriptor_bytes(self, variant: V) -> int:
        """The extended descriptor bytes that follow an encoding of the variant (only an escape has any)."""
        return 0

    def escape_lengths(self) -> set[int]:
        return {self.descriptor_bytes(variant) for variant in self.variants} - {0}

    def payload(self, size: Size) -> P:
        """The payload of a size the size field selects."""
        raise NotImplementedError

    def check_payloads(self) -> None:
        """The form has a payload for each size its size field selects. Needs resolved references."""
        for variant in self.variants:
            sized = self._sized(variant)
            if sized is not None:
                letter, field = sized
                for _, size in field.sizes(letter, variant.encoding.run(letter).width, self.path):
                    self.payload(size)

    def encodings(self) -> list[CompactEncoding[V, P]]:
        """Each variant with its size field at each value the field takes, in table order. Needs resolved references."""
        found: list[CompactEncoding[V, P]] = []
        for variant in self.variants:
            pattern = variant.encoding
            sized = self._sized(variant)
            if sized is None:
                found.append(CompactEncoding(variant, pattern, None))
                continue
            letter, field = sized
            for value, size in field.sizes(letter, pattern.run(letter).width, self.path):
                found.append(CompactEncoding(variant, pattern.with_value(letter, value), self.payload(size)))
        return found

    def key(self, variant: V) -> Pattern[EaCompactPattern]:
        """The variant's key in the compact space: the size field takes only its values. Needs resolved references."""
        sized = self._sized(variant)
        if sized is None:
            return Pattern(variant.encoding)
        letter, field = sized
        values = field.field_values(letter, variant.encoding.run(letter).width, self.path)
        return Pattern(variant.encoding, {letter: values} if values is not None else {})

    def payload_name(self, payload: P) -> str:
        """The name of a payload in a notation: disp8s, abs64, imm32s, immsf."""
        raise NotImplementedError

    def size_name(self, letter: str) -> str:
        """The name of the payload whose size field letter selects the size: disp(d), imm(d)f."""
        raise NotImplementedError

    def notation(self, variant: V, payload: str | None) -> str | None:
        """The notation of an encoding of the variant, with payload as the name of its payload; None when the encoding
        has no notation of its own (EXT: the extended form that follows it writes the operand).
        """
        raise NotImplementedError

    def encoding_summary(self, variant: V, payload: str | None) -> str:
        """What an encoding of the variant without a notation selects, as the index table says it, with payload as the
        name of its payload.
        """
        raise NotImplementedError

    def notations(self) -> list[str]:
        """The assembler notation of each encoding that has one, as manual Table 6-1 and 6.3 write it."""
        notations = (
            self.notation(found.variant, self.payload_name(found.payload) if found.payload is not None else None)
            for found in self.encodings()
        )
        return [notation for notation in notations if notation is not None]

    def field_payload_name(self, variant: V) -> str | None:
        """The name of the variant's payload with the letter of the size field in parentheses for its size: disp(d);
        None when the variant appends no payload.
        """
        sized = self._sized(variant)
        return self.size_name(sized[0]) if sized is not None else None

    def field_notations(self) -> list[str | None]:
        """The notation of each variant, with the letter of the size field in parentheses for the payload size."""
        return [self.notation(variant, self.field_payload_name(variant)) for variant in self.variants]

    def emitted_keys(self, context: LoadContext, parent: Any, where: str) -> list[EmittedKey]:
        return [
            EmittedKey(EaCompactPattern, parent.path, self.key(variant), f"{self.path} {variant.encoding.text}")
            for variant in self.variants
        ]

    @model_validator(mode="after")
    def _one_size_field(self) -> Self:
        sizes = [letter for letter, field in self.fields.labelled() if isinstance(field, EaSizeField)]
        if len(sizes) > 1:
            raise ValueError(f"a compact form has at most one size field, found {sizes}")
        return self


class IntegerCompactForm[V: CompactVariant](CompactForm[V, Payload]):
    """A compact form whose payload is an integer as wide as its size."""

    def prefix(self) -> str:
        """What the payload holds in a payload name: disp, abs, imm."""
        raise NotImplementedError

    def payload(self, size: Size) -> Payload:
        return Payload(size.bytes * 8)

    def payload_name(self, payload: Payload) -> str:
        return payload.notation(self.prefix())

    def size_name(self, letter: str) -> str:
        return f"{self.prefix()}({letter})"
