"""State records: each unit has at most state_records/user.yaml and state_records/supervisor.yaml (U-135)."""

from __future__ import annotations

from typing import Any

from bedrock.collection import Collection
from bedrock.collection.layout.directory import DirectoryLayout
from bedrock.cpuid.index import CpuidIndex
from bedrock.errors import LoadError
from bedrock.key.name import Name
from bedrock.key.scope import CollectionScope
from bedrock.loader.context import LoadContext
from bedrock.loader.kind import CollectionKind, load_element
from bedrock.register.range import group_of
from bedrock.register.width import WidthRule
from bedrock.state_record import FIXED_SLOT_BYTES, StateRecord, Unit
from bedrock.state_record.field import PresenceField, ValueField
from bedrock.state_record.slot import RecordPackedSlot
from bedrock.unit import Unit as IsaUnit


class StateRecordKind(CollectionKind[IsaUnit, StateRecord]):
    """The two record places of an owner. Which ones it has is known from which files exist."""

    files = ("user", "supervisor")

    def load(self, context: LoadContext, unit: IsaUnit) -> Collection[Any, StateRecord] | None:
        directory = self.layout.root(unit.root)
        found = [file for file in self.files if context.exists(f"{directory}/{file}.yaml")]
        if not found:
            return None
        records: Collection[Any, StateRecord] = Collection((), ())
        records.path, records.layout = f"{unit.path}/{self.name}", self.layout
        for file in found:
            relative = f"{directory}/{file}.yaml"
            record = load_element(context, StateRecord, context.read(relative), relative, directory, records.path, unit)
            assert isinstance(record, StateRecord)
            records.add(record, record.name)
        return records

    def check(self, context: LoadContext, unit: IsaUnit, records: Collection[Any, StateRecord]) -> None:
        rules = context.visible_members(WidthRule, unit.path)
        for record in records:
            record._units = _units(context, record, rules)
            _check_names(record)
            for slot in record.slots:
                if isinstance(slot, RecordPackedSlot):
                    _check_packed(context, record, slot)
        for index in (entity for entity in context.registry if isinstance(entity, CpuidIndex)):
            for letter, field in index.fields.labelled():
                if field.revision_of is None or field.revision_of.get() not in records:
                    continue
                record, width = field.revision_of.get(), index.field_width(letter)
                if record.revision >= 1 << width:
                    raise LoadError(
                        f"{field.path}: revision {record.revision} of {record.path} does not fit {width} bits"
                    )


def _units(context: LoadContext, record: StateRecord, rules: dict[Any, WidthRule]) -> list[Unit]:
    units: list[Unit] = []
    for slot in record.slots:
        if isinstance(slot, RecordPackedSlot):
            units.append(Unit(slot.name, slot.align or 1, slot.bytes))
            continue
        for position, register in enumerate(slot.expand(context.registry)):
            group = group_of(context.registry, register)
            align = (slot.align or 1) if position == 0 else 1
            if isinstance(group.width, int):
                if group.width > FIXED_SLOT_BYTES * 8:
                    raise LoadError(f"{record.path}: {register.path} is wider than a {FIXED_SLOT_BYTES}-byte slot")
                units.append(Unit(register.name, align, FIXED_SLOT_BYTES))
            else:
                units.append(Unit(register.name, align, 0, rules[group.width]))
    return units


def _check_names(record: StateRecord) -> None:
    names = [unit.name for unit in record.units]
    if repeated := sorted({name for name in names if names.count(name) > 1}):
        raise LoadError(f"{record.path}: slot units repeat: {repeated}")


def _check_packed(context: LoadContext, record: StateRecord, slot: RecordPackedSlot) -> None:
    """A value field is as wide as its register; a presence field has one bit per unit it spans, each at most once."""
    names = [unit.name for unit in record.units]
    covered: set[str] = set()
    for letter, field in slot.fields.labelled():
        width = slot.field_width(letter)
        if isinstance(field, ValueField):
            group = group_of(context.registry, field.state.get())
            if group.width != width:
                raise LoadError(f"{field.path}: {width} bits; {field.state.path} is {group.width}")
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


STATE_RECORDS = StateRecordKind(
    "state_records",
    DirectoryLayout("state_records", "state_record", "state_record"),
    Collection[Name[CollectionScope], StateRecord],
)
