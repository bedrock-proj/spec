"""Ordered slot layout calculation and `Record` base declaration (D5, D7)."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

from pydantic import Field as PydanticField
from pydantic import PrivateAttr

from bedrock.declaration.entity import Entity
from bedrock.declaration.error import LoadError
from bedrock.declaration.path import Path
from bedrock.declaration.specification import Spec
from bedrock.record.field import PresenceField, ValueField
from bedrock.record.slot import PackedSlot, RecordSlot, RegisterRangeSlot, RegisterSlot, WordSlot
from bedrock.register import Register
from bedrock.register.group import RegisterGroup
from bedrock.register.width import WidthRule
from bedrock.size import BYTE


@dataclass(frozen=True)
class SlotUnit:
    """Expanded slot unit whose byte size is fixed or computed from a `WidthRule`."""

    name: str
    align: int
    fixed_bytes: int
    rule: WidthRule | None = None

    def size(self, value: int = 0) -> int:
        """Return this unit's byte size for implementation width parameter `value`."""
        return self.rule.bits(value) // BYTE if self.rule is not None else self.fixed_bytes


@dataclass(frozen=True)
class PlacedSlot:
    """Resolved byte placement of one `SlotUnit` inside a `Record`."""

    name: str
    offset: int
    size: int
    padding_before: int


@dataclass(frozen=True)
class RecordPlacement:
    """Resolved offsets, padding, and total byte size of a `Record`."""

    slots: tuple[PlacedSlot, ...]
    size: int
    trailing_padding: int


def _align_up(value: int, align: int) -> int:
    remainder = value % align
    return value if remainder == 0 else value + align - remainder


def place_slots(units: Sequence[tuple[str, int, int]], record_align: int) -> RecordPlacement:
    """Compute offsets, pre-slot alignment padding, trailing padding, and total record size."""
    offset = 0
    placed: list[PlacedSlot] = []
    for name, size, align in units:
        aligned = _align_up(offset, align)
        padding = aligned - offset
        placed.append(PlacedSlot(name=name, offset=aligned, size=size, padding_before=padding))
        offset = aligned + size
    total = _align_up(offset, record_align)
    return RecordPlacement(slots=tuple(placed), size=total, trailing_padding=total - offset)


def parse_record_slot(
    raw: object,
    *,
    packed_model: type[PackedSlot[Any]] | None,
    allow_word: bool,
    allow_range: bool,
) -> RecordSlot:
    """Parse one raw YAML slot mapping into its concrete `RecordSlot` subtype."""
    if isinstance(raw, RecordSlot):
        return raw
    if not isinstance(raw, dict):
        raise ValueError(f"record slot must be a mapping, got {type(raw).__name__}")
    if "register" in raw:
        return RegisterSlot.model_validate(raw)
    if "registers" in raw:
        if not allow_range:
            raise ValueError("register range slot is not allowed in this record kind")
        return RegisterRangeSlot.model_validate(raw)
    if "layout" in raw:
        if packed_model is None:
            raise ValueError("packed slot is not allowed in this record kind")
        return packed_model.model_validate(raw)
    if allow_word:
        return WordSlot.model_validate(raw)
    raise ValueError(f"unsupported record slot entry: {raw!r}")


def parse_record_slots(
    raw: object,
    *,
    packed_model: type[PackedSlot[Any]] | None,
    allow_word: bool,
    allow_range: bool,
) -> list[RecordSlot]:
    """Parse a YAML `slots` sequence into typed `RecordSlot` instances."""
    if not isinstance(raw, list):
        raise ValueError("record slots must be a YAML sequence")
    return [
        parse_record_slot(item, packed_model=packed_model, allow_word=allow_word, allow_range=allow_range)
        for item in raw
    ]


def _register_unit(
    name: str,
    align: int,
    reg: Register,
    spec: Spec,
    record_path: Path,
    slot_bytes: int,
) -> SlotUnit:
    group_path = reg.path.parent
    if group_path is None:
        raise LoadError(f"{record_path}: register {reg.path} has no enclosing group")
    group = spec.require(group_path, RegisterGroup)
    if group.bits is None:
        return SlotUnit(name=name, align=align, fixed_bytes=0, rule=group.rule)
    max_bits = slot_bytes * BYTE
    if group.bits > max_bits:
        raise LoadError(f"{record_path}: {reg.path} is {group.bits} bits, wider than a {slot_bytes}-byte slot")
    return SlotUnit(name=name, align=align, fixed_bytes=slot_bytes)


def _check_packed_slot(
    spec: Spec,
    record_path: Path,
    slot: PackedSlot[Any],
    unit_names: list[str],
    covered: set[str],
) -> None:
    assert slot.layout is not None
    slot.layout.check_value_tables()
    for _, field in slot.layout.labelled():
        if isinstance(field, ValueField):
            state = field.state.target
            state_group_path = state.path.parent
            if state_group_path is None:
                raise LoadError(f"{field.path}: register {state.path} has no enclosing group")
            group = spec.require(state_group_path, RegisterGroup)
            layout = state.effective_layout
            used = max((item.bits.msb for item in layout.fields), default=-1) + 1 if layout is not None else group.bits
            if used is None or used > field.width:
                expected = group.width_text if used is None else str(used)
                raise LoadError(f"{field.path}: {field.width} bits cannot hold {field.state.path} ({expected} bits)")
        elif isinstance(field, PresenceField):
            start_name, end_name = field.slots.start, field.slots.end
            for endpoint in (start_name, end_name):
                if endpoint not in unit_names or endpoint == slot.identity:
                    raise LoadError(f"{field.path}: {endpoint!r} is not another slot unit of {record_path}")
            start_idx = unit_names.index(start_name)
            end_idx = unit_names.index(end_name)
            if end_idx < start_idx:
                raise LoadError(f"{field.path}: slot span {start_name!r}..{end_name!r} is out of order")
            spanned = unit_names[start_idx : end_idx + 1]
            if len(spanned) != field.width:
                raise LoadError(f"{field.path}: {field.width} presence bits for {len(spanned)} slot units")
            if overlap := covered & set(spanned):
                raise LoadError(f"{field.path}: slot units {sorted(overlap)} already have presence bits")
            covered.update(spanned)


class Record[S: RecordSlot](Entity):
    """Architectural memory or stack record owning ordered slots and alignment rules (D5, D7)."""

    align: int = PydanticField(gt=0)
    slots: tuple[S, ...] = ()
    _units: tuple[SlotUnit, ...] = PrivateAttr(default=())

    @property
    def is_architectural_name(self) -> bool:
        return self.identifier is None

    @property
    def units(self) -> tuple[SlotUnit, ...]:
        """Ordered expanded slot units computed during `check_slots`."""
        return self._units

    def place(self, value: int = 0) -> RecordPlacement:
        """Compute slot offsets and total record size for implementation parameter `value`."""
        return place_slots([(u.name, u.size(value), u.align) for u in self._units], self.align)

    def register_slots(self, spec: Spec) -> None:
        """Bind and register addressable `WordSlot` and `PackedSlot` members (plus packed fields)."""
        for slot in self.slots:
            if isinstance(slot, (WordSlot, PackedSlot)):
                slot.bind_location(self.path.member(slot.identity), self.source_file, self.owner_path)
                spec.register(slot)
                if isinstance(slot, PackedSlot):
                    slot.register_fields(spec)

    def check_slots(self, spec: Spec, slot_bytes: int) -> None:
        """Expand slots into `SlotUnit`s, check name uniqueness, and validate packed slot fields."""
        units: list[SlotUnit] = []
        for slot in self.slots:
            if isinstance(slot, PackedSlot):
                units.append(SlotUnit(name=slot.identity, align=slot.align or 1, fixed_bytes=slot.bytes))
            elif isinstance(slot, WordSlot):
                units.append(SlotUnit(name=slot.identity, align=slot.align or 1, fixed_bytes=slot_bytes))
            elif isinstance(slot, RegisterSlot):
                reg = slot.target.target
                units.append(
                    _register_unit(
                        slot.name or reg.identity,
                        slot.align or 1,
                        reg,
                        spec,
                        self.path,
                        slot_bytes,
                    )
                )
            elif isinstance(slot, RegisterRangeSlot):
                for position, reg in enumerate(slot.registers.expand(spec)):
                    align = (slot.align or 1) if position == 0 else 1
                    units.append(_register_unit(reg.identity, align, reg, spec, self.path, slot_bytes))

        names = [unit.name for unit in units]
        if repeated := sorted({name for name in names if names.count(name) > 1}):
            raise LoadError(f"{self.path}: duplicate slot unit names: {repeated}")
        self._units = tuple(units)

        covered: set[str] = set()
        for slot in self.slots:
            if isinstance(slot, PackedSlot):
                _check_packed_slot(spec, self.path, slot, names, covered)
