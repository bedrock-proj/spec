from __future__ import annotations

from typing import Any

from bedrock.collection import Collection
from bedrock.collection.layout.directory import DirectoryLayout
from bedrock.key.name import Name
from bedrock.key.scope import CollectionScope
from bedrock.loader.context import LoadContext
from bedrock.loader.kind import CollectionKind
from bedrock.stack_record import StackRecord
from bedrock.unit import Unit


class StackRecordKind(CollectionKind[Unit, StackRecord]):
    def check(self, context: LoadContext, unit: Unit, records: Collection[Any, StackRecord]) -> None:
        for record in records:
            record.check_slots(context)


STACK_RECORDS = StackRecordKind(
    "stack_records",
    DirectoryLayout("stack_records", "stack_record", "stack_record"),
    Collection[Name[CollectionScope], StackRecord],
)
