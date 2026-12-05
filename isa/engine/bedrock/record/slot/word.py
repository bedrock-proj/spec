"""Named architectural word-sized slot inside a `Record` or `Frame` payload (D5)."""

from __future__ import annotations

from bedrock.declaration.entity import Entity
from bedrock.record.slot import RecordSlot


class WordSlot(RecordSlot, Entity):
    """Named single-slot entry holding an unlaid-out word value or payload slot."""

    @property
    def is_architectural_name(self) -> bool:
        return True
