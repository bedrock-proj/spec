"""Architectural debug trigger-slot words (`debug/trigger_slot.yaml`, D5)."""

from __future__ import annotations

from pydantic import Field as PydanticField
from pydantic import field_validator

from bedrock.declaration.collection import Collection, collection_from_mapping, empty_collection
from bedrock.declaration.entity import Entity
from bedrock.declaration.error import LoadError
from bedrock.declaration.key.name import Name
from bedrock.declaration.specification import Spec
from bedrock.layout import LayoutMixin
from bedrock.layout.field import Field


class TriggerWord(Entity, LayoutMixin[Field]):
    """One architectural word inside a `TriggerSlot`, selected by `DTRSEL.BANK`."""

    bank: int = PydanticField(ge=0)

    @property
    def is_architectural_name(self) -> bool:
        return True

    @property
    def number(self) -> int:
        return self.bank


class TriggerSlot(Entity):
    """Per-processor hardware debug trigger slot bank array (`debug/trigger_slot.yaml`)."""

    words: Collection[Name, TriggerWord] = PydanticField(default_factory=lambda: empty_collection("words", TriggerWord))

    @field_validator("words", mode="before")
    @classmethod
    def _coerce_words(cls, raw: object) -> Collection[Name, TriggerWord]:
        return collection_from_mapping(
            raw,
            section="words",
            element_type=TriggerWord,
            source_file="trigger_slot.yaml",
        )

    @property
    def is_architectural_name(self) -> bool:
        return self.identifier is None

    def register_words(self, spec: Spec) -> None:
        """Bind and register each `TriggerWord` and its layout fields."""
        for word in self.words:
            word.bind_location(self.path.member(word.identity), self.source_file, self.owner_path)
            spec.register(word)
            word.register_fields(spec)

    def check_words(self, word_bits: int) -> None:
        """Verify unique bank numbers and matching word layout widths."""
        seen_banks: dict[int, TriggerWord] = {}
        for word in self.words:
            if word.bank in seen_banks:
                other = seen_banks[word.bank]
                raise LoadError(f"{word.path}: duplicate bank {word.bank} already used by {other.path}")
            seen_banks[word.bank] = word
            if word.layout is not None:
                if word.layout.width != word_bits:
                    raise LoadError(f"{word.path}: layout is {word.layout.width} bits, expected {word_bits}")
                word.layout.check_value_tables()
