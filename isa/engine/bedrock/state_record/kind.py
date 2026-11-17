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
from bedrock.register.width import WidthRule
from bedrock.state_record import StateRecord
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
            records.add(record, record.identity)
        return records

    def check(self, context: LoadContext, unit: IsaUnit, records: Collection[Any, StateRecord]) -> None:
        rules = context.visible_members(WidthRule, unit.path)
        for record in records:
            record.check_slots(context, rules)
        for index in (entity for entity in context.registry if isinstance(entity, CpuidIndex)):
            for letter, field in index.fields.labelled():
                if field.revision_of is None or field.revision_of.get() not in records:
                    continue
                record, width = field.revision_of.get(), index.field_width(letter)
                if record.revision >= 1 << width:
                    raise LoadError(
                        f"{field.path}: revision {record.revision} of {record.path} does not fit {width} bits"
                    )


STATE_RECORDS = StateRecordKind(
    "state_records",
    DirectoryLayout("state_records", "state_record", "state_record"),
    Collection[Name[CollectionScope], StateRecord],
)
