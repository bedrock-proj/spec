from __future__ import annotations

from typing import ClassVar, Self

from pydantic import Field, model_validator

from bedrock.bits.layout import LayoutMixin
from bedrock.cpuid.field import CpuidField, CpuidFieldKind
from bedrock.entity import Entity
from bedrock.value_set import ValueRange
from bedrock.value_table.owner import ValueTableOwnerMixin


class CpuidIndex(Entity, LayoutMixin[CpuidField], ValueTableOwnerMixin):
    """One 64-bit result of a leaf. index is a number or, for a dense array of like results, a range.

    Index 0 is the common header every leaf has, so a declared index starts at 1. A number field whose values have
    names points at a value table beside the declaration.
    """

    result_bits: ClassVar[int] = 64

    index: int | ValueRange = Field(union_mode="left_to_right")
    description: str

    @model_validator(mode="after")
    def _result(self) -> Self:
        if self.span.start < 1:
            raise ValueError("index 0 is the leaf header; a declared index starts at 1")
        if self.layout is None:
            raise ValueError("a CPUID index needs the layout of its result")
        if self.layout.width != self.result_bits:
            raise ValueError(f"layout is {self.layout.width} bits; a CPUID result is {self.result_bits}")
        for letter, field in self.fields.labelled():
            width = self.field_width(letter)
            largest = self._largest(letter)
            if field.kind is CpuidFieldKind.PREDICATE and width != 1:
                raise ValueError(f"{field.name}: a predicate is one bit")
            if field.value is not None and not 0 <= field.value <= largest:
                raise ValueError(f"{field.name}: value {field.value} does not fit in {width} bits")
            if field.range is not None:
                last = field.range.start if field.range.end is None else field.range.end
                if field.range.start < 0 or last > largest:
                    raise ValueError(f"{field.name}: the range does not fit in {width} bits (0 through {largest})")
        return self

    def _largest(self, letter: str) -> int:
        """The largest value the bits of the field at letter hold."""
        return (1 << self.field_width(letter)) - 1

    def values(self, field: CpuidField) -> ValueRange | None:
        """The values field takes when it declares a range. A range without an end runs to the largest value that
        the field's bits hold.
        """
        if field.range is None:
            return None
        letter = next(letter for letter, member in self.fields.labelled() if member is field)
        end = self._largest(letter) if field.range.end is None else field.range.end
        return ValueRange(start=field.range.start, end=end)

    @property
    def number(self) -> int | ValueRange:
        return self.index

    @property
    def span(self) -> ValueRange:
        """The indices this result covers: the range, or the one index as a range of one."""
        return ValueRange(start=self.index, end=self.index) if isinstance(self.index, int) else self.index
