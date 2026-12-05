"""Bit-pattern `Layout` and `LayoutMixin` binding letters to `Field` bit ranges (D5)."""

from __future__ import annotations

from typing import Self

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
from bedrock.layout.field import Field
from bedrock.value_table import ValueTable

Field.model_rebuild(_types_namespace={"ValueTable": ValueTable})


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
