"""State records: each unit has at most state_records/user.yaml and state_records/supervisor.yaml (U-135)."""

from __future__ import annotations

from typing import Any

from bedrock.collection import Collection
from bedrock.collection.layout.directory import DirectoryLayout
from bedrock.key.name import Name
from bedrock.key.scope import CollectionScope
from bedrock.loader.context import LoadContext
from bedrock.loader.element import load_element
from bedrock.loader.kind import CollectionKind
from bedrock.path import child_path
from bedrock.state_record import StateRecord
from bedrock.unit import Unit


class StateRecordKind(CollectionKind[Unit, StateRecord]):
    """The two record places of an owner. Which ones it has is known from which files exist."""

    files = ("user", "supervisor")

    def load(self, context: LoadContext, unit: Unit) -> Collection[Any, StateRecord] | None:
        directory = self.layout.root(unit.root)
        found = [file for file in self.files if context.exists(f"{directory}/{file}.yaml")]
        if not found:
            return None
        records: Collection[Any, StateRecord] = Collection((), ())
        records.path, records.layout = child_path(unit.path, self.name), self.layout
        for file in found:
            relative = f"{directory}/{file}.yaml"
            data = context.read(relative)
            record = load_element(context, StateRecord, data, relative, directory, records.path, unit, unit.path)
            assert isinstance(record, StateRecord)
            records.add(record, record.identity)
        return records

    def check(self, context: LoadContext, unit: Unit, records: Collection[Any, StateRecord]) -> None:
        for record in records:
            record.check_slots(context)


STATE_RECORDS = StateRecordKind(
    "state_records",
    DirectoryLayout("state_records", "state_record", "state_record"),
    Collection[Name[CollectionScope], StateRecord],
)
