"""Save/restore `StateRecord` declarations (`state_records/{user,supervisor}.yaml`, D5)."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from fractions import Fraction
from typing import Annotated

from pydantic import Field, field_validator

from bedrock.declaration.error import LoadError
from bedrock.declaration.specification import Spec
from bedrock.record import Record, parse_record_slots
from bedrock.record.field import PresenceField, ValueField
from bedrock.record.slot import PackedSlot, RecordSlot, RegisterRangeSlot, RegisterSlot
from bedrock.register.width import WidthRule


class StateRecordPlace(StrEnum):
    """Architectural privilege boundary selecting a unit's state record."""

    USER = "user"
    SUPERVISOR = "supervisor"


StatePackedField = Annotated[ValueField | PresenceField, Field(discriminator="kind")]
StateSlot = RegisterSlot | RegisterRangeSlot | PackedSlot[StatePackedField]


@dataclass(frozen=True)
class LinearSize:
    """Symbolic byte count `constant + factor * symbol` linear in an implementation `WidthRule`."""

    constant: int
    factor: Fraction

    @property
    def term_numerator(self) -> str:
        if not self.factor or self.factor.numerator == 1:
            return ""
        return str(self.factor.numerator)

    @property
    def term_denominator(self) -> str:
        if not self.factor or self.factor.denominator == 1:
            return ""
        return f"/{self.factor.denominator}"

    def is_zero(self) -> bool:
        return self.constant == 0 and self.factor == 0


@dataclass(frozen=True)
class SymbolicSlotRow:
    """Derived placement row (register, series, packed slot, or padding) inside a `StateRecord`."""

    offset: LinearSize
    name: str
    count: int
    unit: LinearSize | None
    first: str
    last: str
    slot: StateSlot | None


@dataclass(frozen=True)
class SymbolicRecordLayout:
    """Complete linear placement summary of a `StateRecord`."""

    symbol_short: str | None
    symbol_text: str | None
    align: int
    total: LinearSize | None
    end: LinearSize
    rows: tuple[SymbolicSlotRow, ...]


def _subtract_linear(left: LinearSize, right: LinearSize) -> LinearSize:
    return LinearSize(left.constant - right.constant, left.factor - right.factor)


def _fit_linear(points: list[tuple[int, int]], what: str) -> LinearSize:
    (s0, b0), (s1, b1) = points[0], points[1]
    factor = Fraction(b1 - b0, s1 - s0)
    constant = b0 - factor * s0
    if constant.denominator != 1 or any(b != constant + factor * s for s, b in points):
        raise LoadError(f"{what} is not a constant plus a multiple of the width symbol")
    return LinearSize(int(constant), factor)


class StateRecord(Record[StateSlot]):
    """Unit state save/restore record supporting registers, register ranges, and packed slots."""

    place_kind: StateRecordPlace | None = None

    @field_validator("slots", mode="before")
    @classmethod
    def _parse_slots(cls, raw: object) -> list[RecordSlot]:
        return parse_record_slots(raw, packed_model=PackedSlot[StatePackedField], allow_word=False, allow_range=True)

    def _width_rule(self, spec: Spec) -> WidthRule | None:
        rules = {id(unit.rule): unit.rule for unit in self.units if unit.rule is not None}
        if len(rules) > 1:
            values = {rule.values(spec) for rule in rules.values()}
            symbols = {rule.symbol for rule in rules.values()}
            if len(values) > 1 or len(symbols) > 1:
                raise LoadError(f"{self.path} follows width rules with different values")
        return next(iter(rules.values()), None)

    def symbolic_layout(self, spec: Spec) -> SymbolicRecordLayout:
        """Compute exact fixed or width-rule-parameterized byte offsets and sizes for documentation."""
        rule = self._width_rule(spec)
        values = rule.values(spec) if rule is not None else (0,)
        placements = [self.place(value) for value in values]
        symbols = [rule.symbol_value(value) if rule is not None else 0 for value in values]
        unit_sizes: list[tuple[LinearSize, LinearSize]] = []
        for idx in range(len(self.units)):
            if rule is None:
                placed = placements[0].slots[idx]
                unit_sizes.append((LinearSize(placed.offset, Fraction(0)), LinearSize(placed.size, Fraction(0))))
            else:
                what = f"{self.path} slot {placements[0].slots[idx].name}"
                offset = _fit_linear([(s, p.slots[idx].offset) for s, p in zip(symbols, placements, strict=True)], what)
                size = _fit_linear([(s, p.slots[idx].size) for s, p in zip(symbols, placements, strict=True)], what)
                unit_sizes.append((offset, size))

        if rule is None:
            total: LinearSize | None = LinearSize(placements[0].size, Fraction(0))
        else:
            try:
                total = _fit_linear(
                    [(s, p.size) for s, p in zip(symbols, placements, strict=True)], f"{self.path} size"
                )
            except LoadError:
                total = None

        rows: list[SymbolicSlotRow] = []
        index = 0
        end = LinearSize(0, Fraction(0))
        for slot in self.slots:
            count = len(slot.registers.expand(spec)) if isinstance(slot, RegisterRangeSlot) else 1
            offset, unit = unit_sizes[index]
            if offset != end:
                rows.append(SymbolicSlotRow(end, "", 0, _subtract_linear(offset, end), "", "", None))
            names = [self.units[index + pos].name for pos in range(count)]
            rows.append(SymbolicSlotRow(offset, names[0], count, unit, names[0], names[-1], slot))
            index += count
            last_offset, last_unit = unit_sizes[index - 1]
            end = LinearSize(last_offset.constant + last_unit.constant, last_offset.factor + last_unit.factor)
        if total is None or total != end:
            pad_unit = _subtract_linear(total, end) if total is not None else None
            rows.append(SymbolicSlotRow(end, "", 0, pad_unit, "", "", None))

        return SymbolicRecordLayout(
            symbol_short=rule.symbol[0] if rule is not None else None,
            symbol_text=rule.symbol[1] if rule is not None else None,
            align=self.align,
            total=total,
            end=end,
            rows=tuple(rows),
        )
