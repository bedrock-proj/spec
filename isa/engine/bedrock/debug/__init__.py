"""Architectural debug triggers (manual 15.2): the words of one trigger slot, read and written through DTRDATA."""

from __future__ import annotations

from pydantic import Field

from bedrock.bits.field import BitField
from bedrock.bits.layout import LayoutMixin
from bedrock.collection import Collection, NamedByKeyMixin
from bedrock.entity import Entity
from bedrock.key.keys import Keys
from bedrock.key.name import Name
from bedrock.key.number import Number
from bedrock.key.scope import CollectionScope

WORD_BITS = 64


class TriggerWord(Entity, LayoutMixin[BitField], NamedByKeyMixin):
    """A 64-bit word of a slot; bank is the DTRSEL.BANK value that selects it. A word without a layout is a value."""

    bank: int = Field(ge=0)
    description: str

    @property
    def number(self) -> int:
        return self.bank


class TriggerSlot(Entity):
    """One slot of the per-processor trigger-slot array; CPUID SLOT_COUNT reports how many there are."""

    description: str
    words: Collection[Keys[Name[CollectionScope], Number[int, CollectionScope]], TriggerWord] = Field(
        default_factory=lambda: Collection((), ())
    )
