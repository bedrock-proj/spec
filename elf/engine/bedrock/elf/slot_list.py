"""Records of named 64-bit slots whose offsets follow from their order (U-161): the reserved GOT entries and a TLS
descriptor.
"""

from __future__ import annotations

from pydantic import Field

from bedrock.collection import Collection
from bedrock.entity import Entity
from bedrock.key.name import Name
from bedrock.key.scope import CollectionScope
from bedrock.slot import Placed, SlotListMixin, place
from bedrock.slot.named import NamedSlot


class SlotList(Entity, SlotListMixin):
    """Slots in order; align is the alignment of the whole record."""

    description: str
    slots: Collection[Name[CollectionScope], NamedSlot] = Field(default_factory=lambda: Collection((), ()))

    def layout(self) -> tuple[list[Placed], int]:
        """Each slot at its offset, and the record size."""
        return place([(slot.identity, slot.bytes, slot.bytes) for slot in self.slots], self.align)
