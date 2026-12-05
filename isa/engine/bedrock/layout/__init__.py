"""Bit-pattern `Layout` and `LayoutMixin` binding letters to `Field` bit ranges (D5)."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Protocol, Self

from pydantic import BaseModel, ConfigDict, model_validator
from pydantic import Field as PydanticField

from bedrock.declaration.collection import Collection
from bedrock.declaration.entity import Entity
from bedrock.declaration.error import LoadError
from bedrock.declaration.key.bit_range import BitRange
from bedrock.declaration.key.name import Name
from bedrock.declaration.key.pattern import Pattern
from bedrock.declaration.path import Path
from bedrock.declaration.specification import Spec
from bedrock.declaration.tex_text import TexText
from bedrock.layout.field import Field
from bedrock.value_table import Row, ValueTable

Field.model_rebuild(_types_namespace={"ValueTable": ValueTable})


class HeaderFieldLike(Protocol):
    """Architectural bit slice with fixed name, bit bounds, and description (D5)."""

    @property
    def name(self) -> str: ...

    @property
    def msb(self) -> int: ...

    @property
    def lsb(self) -> int: ...

    @property
    def description(self) -> str: ...


@dataclass(frozen=True)
class BitSpan:
    """Contiguous MSB..LSB slice inside a bit layout, backing either a field or reserved bits."""

    msb: int
    lsb: int
    field: Field | None
    letter: str
    label: str = ""
    description: TexText | str = ""

    @property
    def width(self) -> int:
        return self.msb - self.lsb + 1

    @property
    def bits_range(self) -> str:
        return str(self.msb) if self.msb == self.lsb else f"{self.msb}..{self.lsb}"


def header_spans(fields: Sequence[HeaderFieldLike], width: int) -> tuple[BitSpan, ...]:
    """Convert fixed MSB..LSB header fields into full `width`-bit `BitSpan` runs with reserved gaps."""
    ordered = sorted(fields, key=lambda item: -item.msb)
    by_msb = {item.msb: item for item in ordered}
    spans: list[BitSpan] = []
    pos = width - 1
    while pos >= 0:
        item = by_msb.get(pos)
        if item is not None:
            spans.append(
                BitSpan(
                    msb=item.msb,
                    lsb=item.lsb,
                    field=None,
                    letter="",
                    label=item.name,
                    description=item.description,
                )
            )
            pos = item.lsb - 1
            continue
        low = pos
        while low - 1 >= 0 and not any(f.lsb <= low - 1 <= f.msb for f in ordered):
            low -= 1
        spans.append(BitSpan(msb=pos, lsb=low, field=None, letter="_"))
        pos = low - 1
    return tuple(spans)


class Layout[F: Field](BaseModel):
    """Parsed bit-string pattern with exact letter-to-field bijection and bound `BitRange`s."""

    model_config = ConfigDict(extra="forbid", arbitrary_types_allowed=True)

    pattern: Pattern
    fields: Collection[Name, F]
    by_letter: dict[str, F] = PydanticField(default_factory=dict)

    @model_validator(mode="before")
    @classmethod
    def _coerce_input(cls, data: object) -> object:
        if not isinstance(data, dict):
            return data
        raw_pattern = data.get("pattern")
        if isinstance(raw_pattern, str):
            data = dict(data)
            data["pattern"] = Pattern(raw_pattern)
        return data

    @model_validator(mode="after")
    def _bind_and_check(self) -> Self:
        pattern_letters = self.pattern.letters
        declared_letters = set(self.by_letter.keys())
        if pattern_letters != declared_letters:
            missing = sorted(pattern_letters - declared_letters)
            extra = sorted(declared_letters - pattern_letters)
            parts: list[str] = []
            if missing:
                parts.append(f"undeclared pattern letters: {', '.join(missing)}")
            if extra:
                parts.append(f"unused field letters: {', '.join(extra)}")
            raise ValueError("; ".join(parts))

        ordered_items: list[tuple[str, F, BitRange]] = []
        for letter, field in self.by_letter.items():
            try:
                bit_range = self.pattern.single_run(letter)
            except LoadError as error:
                raise ValueError(error.message) from None
            field.bind_bits(bit_range)
            ordered_items.append((letter, field, bit_range))

        ordered_items.sort(key=lambda item: -item[2].msb)
        self.by_letter = {letter: field for letter, field, _ in ordered_items}

        # Populate collection cleanly ordered from MSB to LSB (temporary location until enclosing Entity registers).
        rebuilt: Collection[Name, F] = Collection(self.fields.path, self.fields.element_type)
        for _, field, _ in ordered_items:
            if field._path is None:
                field.bind_location(self.fields.path.child(field.identity), "<layout>", Path.parse("isa"))
            try:
                rebuilt.add(field, Name(field.identity))
            except LoadError as error:
                raise ValueError(error.message) from None
        self.fields = rebuilt
        return self

    @property
    def width(self) -> int:
        return self.pattern.width

    def labelled(self) -> tuple[tuple[str, F], ...]:
        """Return `(letter, field)` pairs ordered from MSB to LSB."""
        return tuple(self.by_letter.items())

    def field_for(self, letter: str) -> F:
        if letter not in self.by_letter:
            raise LoadError(f"no field declared for letter {letter!r}")
        return self.by_letter[letter]

    def bits_of(self, letter: str) -> BitRange:
        return self.field_for(letter).bits

    def check_value_tables(self) -> None:
        """Verify each referenced `ValueTable` width fits inside its field's bit width."""
        for field in self.by_letter.values():
            if field.values is not None:
                table = field.values.target
                if table.width > field.width:
                    raise LoadError(
                        f"{field.name} is {field.width} bits; {table.path} requires {table.width}",
                        path=str(field.path) if field._path is not None else None,
                    )

    def spans(self) -> tuple[BitSpan, ...]:
        """Return fields and reserved bit runs ordered from MSB (`width - 1`) down to `0`."""
        result: list[BitSpan] = []
        occupied = {bit for field in self.by_letter.values() for bit in range(field.bits.lsb, field.bits.msb + 1)}
        by_msb = {field.bits.msb: (letter, field) for letter, field in self.by_letter.items()}
        pos = self.width - 1
        while pos >= 0:
            found = by_msb.get(pos)
            if found is not None:
                letter, field = found
                result.append(
                    BitSpan(
                        msb=field.bits.msb,
                        lsb=field.bits.lsb,
                        field=field,
                        letter=letter,
                        label=field.name,
                        description=field.description or "",
                    )
                )
                pos = field.bits.lsb - 1
                continue
            low = pos
            while low - 1 >= 0 and (low - 1) not in occupied:
                low -= 1
            result.append(BitSpan(msb=pos, lsb=low, field=None, letter="_"))
            pos = low - 1
        return tuple(result)

    def value_tables(self) -> tuple[ValueTable[Row], ...]:
        """Return companion `ValueTable` targets referenced by fields in MSB-to-LSB order."""
        return tuple(field.values.target for field in self.by_letter.values() if field.values is not None)


class LayoutMixin[F: Field](BaseModel):
    """Mixin for declarations carrying a bit-pattern `layout`, `fields` mapping, and `value_tables`."""

    layout: Layout[F] | None = None
    value_tables: tuple[str, ...] = ()

    @model_validator(mode="before")
    @classmethod
    def _bundle_layout_and_fields(cls, data: object) -> object:
        if not isinstance(data, dict):
            return data
        raw_layout = data.get("layout")
        if isinstance(raw_layout, Layout):
            return data
        raw_fields = data.get("fields")
        if raw_layout is None:
            if raw_fields:
                raise ValueError("fields cannot be declared without a layout pattern")
            return data
        if not isinstance(raw_layout, str):
            raise ValueError(f"layout must be a bit-pattern string, got {type(raw_layout).__name__}")
        fields_map = {} if raw_fields is None else raw_fields
        if not isinstance(fields_map, dict):
            raise ValueError("fields must be a mapping from pattern letters to field declarations")
        updated = {k: v for k, v in data.items() if k != "fields"}
        updated["layout"] = {
            "pattern": raw_layout,
            "fields": Collection(Path.parse("fields"), Field),
            "by_letter": fields_map,
        }
        return updated

    def register_fields(self, spec: Spec) -> None:
        """Bind and register each layout field as `#<identity>` under this entity."""
        if not isinstance(self, Entity) or self.layout is None:
            return
        for field in self.layout.by_letter.values():
            field.bind_location(self.path.member(field.identity), self.source_file, self.owner_path)
            spec.register(field)


__all__ = ["Field", "Layout", "LayoutMixin"]
