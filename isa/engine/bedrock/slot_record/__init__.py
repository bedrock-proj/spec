"""Records of slots in order: register slots, packed slots and named slots, laid out by the engine's slot list."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from pydantic import Field, PrivateAttr

from bedrock.collection import Collection
from bedrock.entity import Entity
from bedrock.errors import LoadError
from bedrock.key.slot import Slot
from bedrock.loader.context import LoadContext
from bedrock.register.range import group_of
from bedrock.register.width import WidthRule
from bedrock.slot import Placed, SlotListMixin, place
from bedrock.slot.named import NamedSlot
from bedrock.slot.packed import PackedSlot
from bedrock.slot_record.field import PresenceField, ValueField
from bedrock.slot_record.slot import RegisterSlot

# A slot of a register of fixed width is one zero-extended 64-bit unit.
FIXED_SLOT_BYTES = 8


@dataclass(frozen=True)
class SlotUnit:
    """One slot unit: a register of a register slot, a packed slot or a named slot. rule gives a width the
    implementation picks.
    """

    name: str
    align: int
    fixed_bytes: int
    rule: WidthRule | None = None

    def size(self, value: int) -> int:
        return self.rule.bits(value) // 8 if self.rule is not None else self.fixed_bytes


class SlotRecord[S](Entity, SlotListMixin):
    """A record whose slots of type S are laid out in order."""

    slots: Collection[Slot, S] = Field(default_factory=lambda: Collection((), ()))

    _units: list[SlotUnit] = PrivateAttr(default_factory=list)

    @property
    def units(self) -> list[SlotUnit]:
        """The slot units in order. Set by check_slots once references are resolved."""
        return list(self._units)

    def layout(self, value: int = 0) -> tuple[list[Placed], int]:
        """Each unit's offset and size, and the record size, for the implementation value (VLEN) width rules read."""
        return place([(unit.name, unit.size(value), unit.align) for unit in self._units], self.align)

    def check_slots(self, context: LoadContext, rules: dict[Any, WidthRule]) -> None:
        """Expands the slots into units and checks the packed fields. Needs resolved references."""
        self._units = self._expand(context, rules)
        names = [unit.name for unit in self._units]
        if repeated := sorted({name for name in names if names.count(name) > 1}):
            raise LoadError(f"{self.path}: slot units repeat: {repeated}")
        covered: set[str] = set()
        for slot in self.slots:
            if isinstance(slot, PackedSlot):
                _check_packed(context, self, slot, names, covered)

    def _expand(self, context: LoadContext, rules: dict[Any, WidthRule]) -> list[SlotUnit]:
        units: list[SlotUnit] = []
        for slot in self.slots:
            if isinstance(slot, (PackedSlot, NamedSlot)):
                units.append(SlotUnit(slot.name, getattr(slot, "align", None) or 1, slot.bytes))
                continue
            assert isinstance(slot, RegisterSlot)
            for position, register in enumerate(slot.expand(context.registry)):
                group = group_of(context.registry, register)
                align = (slot.align or 1) if position == 0 else 1
                name = slot.name or register.name
                if isinstance(group.width, int):
                    if group.width > FIXED_SLOT_BYTES * 8:
                        raise LoadError(f"{self.path}: {register.path} is wider than a {FIXED_SLOT_BYTES}-byte slot")
                    units.append(SlotUnit(name, align, FIXED_SLOT_BYTES))
                else:
                    units.append(SlotUnit(name, align, 0, rules[group.width]))
        return units


def _check_packed(context: LoadContext, record: Any, slot: Any, names: list[str], covered: set[str]) -> None:
    """A value field holds every bit its register uses; a presence field has one bit per unit it spans, each unit
    at most once.
    """
    for letter, field in slot.fields.labelled():
        width = slot.field_width(letter)
        if isinstance(field, ValueField):
            state = field.state.get()
            layout = state.bit_layout.layout
            used = (
                layout.runs[0].msb + 1
                if layout is not None and layout.runs
                else group_of(context.registry, state).width
            )
            if not isinstance(used, int) or used > width:
                raise LoadError(f"{field.path}: {width} bits; {field.state.path} uses {used}")
        elif isinstance(field, PresenceField):
            for name in (field.slots.start, field.slots.end):
                if name not in names or name == slot.name:
                    raise LoadError(f"{field.path}: {name} is not another slot unit of {record.path}")
            spanned = names[names.index(field.slots.start) : names.index(field.slots.end) + 1]
            if len(spanned) != width:
                raise LoadError(f"{field.path}: {width} bits for {len(spanned)} slot units")
            if overlap := covered & set(spanned):
                raise LoadError(f"{field.path}: {sorted(overlap)} already have a presence bit")
            covered.update(spanned)
