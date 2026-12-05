"""CPUID result index declaration (`CpuidIndex`, D5)."""

from __future__ import annotations

from typing import Self

from pydantic import Field as PydanticField
from pydantic import model_validator

from bedrock.cpuid.field import CpuidField, NumberField, PredicateField
from bedrock.declaration.entity import Entity
from bedrock.declaration.error import LoadError
from bedrock.declaration.range import Range
from bedrock.layout import LayoutMixin


class CpuidIndex(Entity, LayoutMixin[CpuidField]):
    """One CPUID result register index (or dense homogeneous index range >= 1)."""

    index: int | Range = PydanticField(union_mode="left_to_right")

    @model_validator(mode="after")
    def _validate_structure(self) -> Self:
        if self.span.start < 1:
            raise ValueError("index 0 is reserved for the CPUID leaf header; declared indices start at 1")
        if self.layout is None:
            raise ValueError(f"CPUID index {self.name!r} must declare a layout")
        for field in self.layout.by_letter.values():
            if isinstance(field, PredicateField) and field.width != 1:
                raise ValueError(f"{field.name}: predicate CPUID field must be 1 bit wide")
        return self

    @property
    def is_architectural_name(self) -> bool:
        return True

    @property
    def span(self) -> Range:
        """Inclusive index bounds covered by this declaration."""
        if isinstance(self.index, Range):
            return self.index
        return Range(start=self.index, end=self.index)

    def field_range(self, field: NumberField) -> Range | None:
        """Resolve a `NumberField`'s bounds against its bit width, or `None` if unstated."""
        if field.range is None:
            return None
        return field.range.resolve((1 << field.width) - 1)

    def check_result(self, word_bits: int) -> None:
        """Validate result layout width against `word_bits`, field bounds, and value tables (Q9)."""
        assert self.layout is not None
        if self.layout.width != word_bits:
            raise LoadError(
                f"{self.path}: layout is {self.layout.width} bits; CPUID result width is {word_bits}",
                path=str(self.path) if self._path is not None else None,
            )
        for field in self.layout.by_letter.values():
            largest = (1 << field.width) - 1
            if field.value is not None and not 0 <= field.value <= largest:
                raise LoadError(f"{field.name}: value {field.value} does not fit in {field.width} bits")
            if isinstance(field, NumberField) and field.range is not None:
                resolved = self.field_range(field)
                assert resolved is not None
                if resolved.end > largest:
                    raise LoadError(
                        f"{field.name}: range end {resolved.end} does not fit in {field.width} bits (0..{largest})"
                    )
        self.layout.check_value_tables()
