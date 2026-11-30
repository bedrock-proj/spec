"""State records: the byte-offset diagram, the slot table and the layout of each packed slot of a record."""

from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
from typing import Any

from bedrock.collection import Collection
from bedrock.document.instruction import every_instruction
from bedrock.document.layout import named, render_layout
from bedrock.errors import LoadError
from bedrock.generator.document import Render
from bedrock.generator.latex import escape
from bedrock.instruction import Instruction
from bedrock.instruction.operand.access import Access
from bedrock.instruction.operand.memory import MemoryOperand
from bedrock.isa import IsaSpec
from bedrock.register.width import WidthRule
from bedrock.slot.named import NamedSlot
from bedrock.slot.packed import PackedSlot
from bedrock.slot_record.field import PresenceField
from bedrock.slot_record.slot import RegisterSlot
from bedrock.state_record import StateRecord

# Diagram rows, in units of the record diagram's row height (style/bedrock-reference/memory-record-diagram.sty).
SLOT_ROWS = 2
SERIES_ROWS = 1.5
ROW_INCHES = 0.16


@dataclass(frozen=True)
class Size:
    """A byte count: a constant plus a multiple of the symbol of a width rule (0x40 + 32B)."""

    constant: int
    factor: Fraction

    def tex(self, symbol: str | None, hexadecimal: bool) -> str:
        """The count as TeX: a hexadecimal offset in code type, a byte count as a number, the symbol term in math."""
        constant = rf"\texttt{{0x{self.constant:02X}}}" if hexadecimal else str(self.constant)
        if not self.factor:
            return constant
        assert symbol is not None
        numerator = "" if self.factor.numerator == 1 else str(self.factor.numerator)
        term = f"{numerator}{symbol}" + ("" if self.factor.denominator == 1 else f"/{self.factor.denominator}")
        return f"${term}$" if not self.constant else f"{constant} + ${term}$"


@dataclass(frozen=True)
class Row:
    """One slot of the record: its offset, its name, the bytes of each unit and how many units it has."""

    offset: Size
    name: str
    unit: Size
    count: int
    meaning: str
    first: str
    last: str


def record(render: Render, declared: StateRecord, spec: IsaSpec) -> str:
    """The record's size and alignment, its diagram, its slot table and the layout of each packed slot."""
    rule = _rule(declared)
    sizes = _sizes(declared, rule)
    symbol = rule.symbol if rule is not None else None
    rows: list[Row] = []
    index = 0
    end = Size(0, Fraction(0))
    for slot in declared.slots:
        count = len(slot.expand(spec.registry)) if isinstance(slot, RegisterSlot) else 1
        offset, unit = sizes[index]
        if offset != end:
            rows.append(_padding(end, _minus(offset, end)))
        names = [declared.units[index + position].name for position in range(count)]
        rows.append(Row(offset, _slot_name(slot, names), unit, count, _meaning(render, slot), names[0], names[-1]))
        index += count
        last_offset, last_unit = sizes[index - 1]
        end = Size(last_offset.constant + last_unit.constant, last_offset.factor + last_unit.factor)
    total = _total(declared, rule)
    if total is None or total != end:
        rows.append(_padding(end, _minus(total, end) if total is not None else None))
    view = {
        "caption": named(declared, "Record").title,
        "symbol": symbol,
        "align": declared.align,
        "total": total.tex(symbol[0] if symbol else None, False) if total is not None else None,
        "end": end.tex(symbol[0] if symbol else None, True),
        "rows": [
            {
                "offset": row.offset.tex(symbol[0] if symbol else None, True),
                "name": row.name,
                "count": row.count,
                "unit": row.unit.tex(symbol[0] if symbol else None, False)
                if row.count or row.unit.constant or row.unit.factor
                else None,
                "meaning": row.meaning,
                "first": row.first,
                "last": row.last,
            }
            for row in rows
        ],
        "height": f"{(sum(_rows(row) for row in rows) + 4) * ROW_INCHES:.2f}in",
    }
    layouts = [
        render_layout(
            render,
            named(slot, "Slot"),
            slot.layout,
            dict(slot.fields.labelled()),
            meanings={
                letter: _presence(field) for letter, field in slot.fields.labelled() if isinstance(field, PresenceField)
            },
        )
        for slot in declared.slots
        if isinstance(slot, PackedSlot) and slot.layout is not None
    ]
    return render.template("state_record.tex.j2", record=view, layouts=layouts)


def _presence(field: PresenceField) -> str:
    """The meaning of a presence field: its description, then what a clear bit gives."""
    registers = "the register" if field.slots.start == field.slots.end else "each register"
    return (
        f"{escape(field.description)}\\newline 0: the slot holds no value, and the initial value of {registers} is"
        f" {field.initial}."
    )


def _minus(left: Size, right: Size) -> Size:
    return Size(left.constant - right.constant, left.factor - right.factor)


def _padding(offset: Size, size: Size | None) -> Row:
    """Bytes between slots or at the end that no slot uses; size is None when it depends on the width symbol."""
    return Row(offset, "", size if size is not None else Size(0, Fraction(0)), 0, "Padding", "", "")


def _rows(row: Row) -> float:
    return SLOT_ROWS if row.count <= 1 else SERIES_ROWS * min(row.count, 5)


def _slot_name(slot: Any, names: list[str]) -> str:
    if len(names) > 1:
        return f"{names[0]}–{names[-1]}"
    return names[0]


def _meaning(render: Render, slot: Any) -> str:
    if isinstance(slot, RegisterSlot):
        target = slot.target.path if slot.target is not None else None
        if target is not None:
            return "The value of " + render.reference(target, None, "state record")
        return "The value of each register"
    if isinstance(slot, PackedSlot):
        fields = ", ".join(rf"\texttt{{{escape(field.name)}}}" for _, field in slot.fields.labelled())
        return f"The fields {fields} in the layout of the slot"
    assert isinstance(slot, NamedSlot)
    return escape(slot.description)


def _rule(declared: StateRecord) -> WidthRule | None:
    """The width rule the record's sizes follow; a record follows at most one."""
    rules = {id(unit.rule): unit.rule for unit in declared.units if unit.rule is not None}
    if len(rules) > 1:
        values = {rule.values for rule in rules.values()}
        symbols = {rule.symbol for rule in rules.values()}
        if len(values) > 1 or len(symbols) > 1:
            raise LoadError(f"{declared.path} follows width rules with different values")
    return next(iter(rules.values()), None)


def _fit(points: list[tuple[int, int]], what: str) -> Size:
    """The constant and factor of byte counts that are linear in the symbol value."""
    (s0, b0), (s1, b1) = points[0], points[1]
    factor = Fraction(b1 - b0, s1 - s0)
    constant = b0 - factor * s0
    if constant.denominator != 1 or any(b != constant + factor * s for s, b in points):
        raise LoadError(f"{what} is not a constant plus a multiple of the width symbol")
    return Size(int(constant), factor)


def _sizes(declared: StateRecord, rule: WidthRule | None) -> list[tuple[Size, Size]]:
    """Each unit's offset and size."""
    values = rule.values if rule is not None else (0,)
    layouts = [declared.layout(value)[0] for value in values]
    symbols = [rule.symbol_value(value) if rule is not None else 0 for value in values]
    sizes = []
    for index in range(len(layouts[0])):
        if rule is None:
            placed = layouts[0][index]
            sizes.append((Size(placed.offset, Fraction(0)), Size(placed.size, Fraction(0))))
            continue
        what = f"{declared.path} slot {layouts[0][index].name}"
        offset = _fit([(s, layout[index].offset) for s, layout in zip(symbols, layouts, strict=True)], what)
        size = _fit([(s, layout[index].size) for s, layout in zip(symbols, layouts, strict=True)], what)
        sizes.append((offset, size))
    return sizes


def _total(declared: StateRecord, rule: WidthRule | None) -> Size | None:
    """The record size, or None when the end padding makes it not linear in the width symbol."""
    if rule is None:
        return Size(declared.layout(0)[1], Fraction(0))
    points = [(rule.symbol_value(value), declared.layout(value)[1]) for value in rule.values]
    try:
        return _fit(points, f"{declared.path} size")
    except LoadError:
        return None


def transfers(render: Render, records: Collection[Any, StateRecord], spec: IsaSpec) -> str:
    """Each state record of every unit, the instruction that writes it and the instruction that reads it."""
    users: dict[str, dict[Access, list[Instruction]]] = {}
    for instruction in every_instruction(spec):
        for form in instruction.forms:
            for operand in instruction.implicit_operands(form):
                if isinstance(operand, MemoryOperand) and isinstance(operand.record.get(), StateRecord):
                    found = users.setdefault(operand.record.path, {}).setdefault(operand.access, [])
                    if instruction not in found:
                        found.append(instruction)
    rows = [
        (entity, users.get(entity.path, {}).get(Access.WRITE, []), users.get(entity.path, {}).get(Access.READ, []))
        for entity in spec.registry
        if isinstance(entity, StateRecord)
    ]
    return render.template("state_record_transfers.tex.j2", rows=rows)
