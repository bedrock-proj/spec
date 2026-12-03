"""Page tables (manual 7.2-7.5): one hierarchy of levels, the descriptors every level uses, and the paging formats.

A paging format differs from another only in the level its walk starts at (LA45 at L3, LA56 at L4).
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from typing import Self

from pydantic import Field, model_validator

from bedrock.bits.field import BitField
from bedrock.bits.layout import LayoutMixin
from bedrock.collection import Collection, NamedByKeyMixin
from bedrock.entity import Entity
from bedrock.key.name import Name
from bedrock.key.scope import CollectionScope
from bedrock.local_name import LocalName
from bedrock.ref import Ref
from bedrock.value_table.named import TableValue
from bedrock.value_table.owner import ValueTableOwnerMixin

DESCRIPTOR_BYTES = 8


class LevelFieldKind(StrEnum):
    """sign extends the bit below it; index selects an entry of one level; offset is the byte offset."""

    SIGN = "sign"
    INDEX = "index"
    OFFSET = "offset"


class LevelField(BitField):
    kind: LevelFieldKind


class Descriptor(Entity, LayoutMixin[BitField], NamedByKeyMixin):
    """One 64-bit page-table entry layout; _ marks bits that must be zero."""

    description: str


@dataclass(frozen=True)
class Level:
    """A level of the walk, from an index field: its table object and the leaf that may end the walk there."""

    name: str
    index_bits: int
    leaf_offset_bits: int

    @property
    def entries(self) -> int:
        return 1 << self.index_bits

    @property
    def table_bytes(self) -> int:
        return self.entries * DESCRIPTOR_BYTES

    @property
    def leaf_bytes(self) -> int:
        return 1 << self.leaf_offset_bits


class PagingFormat(Entity, NamedByKeyMixin):
    """A paging format: its walk starts at root; selector is its PTCR.TT value."""

    description: str
    root: LocalName[LevelField]
    selector: Ref[TableValue]


class PageTable(Entity, LayoutMixin[LevelField], ValueTableOwnerMixin):
    """The page-table hierarchy. Its layout is the linear address of the deepest format: sign, the index field of
    each level from the highest, then the offset.
    """

    description: str
    formats: Collection[Name[CollectionScope], PagingFormat] = Field(default_factory=lambda: Collection((), ()))
    descriptors: Collection[Name[CollectionScope], Descriptor] = Field(default_factory=lambda: Collection((), ()))

    @model_validator(mode="after")
    def _roots(self) -> Self:
        indices = {field.name: field for field in self.fields if field.kind is LevelFieldKind.INDEX}
        for paging in self.formats:
            if paging.root.name not in indices:
                raise ValueError(f"{paging.name}: root {paging.root.name} is not an index field")
            paging.root.bind(indices[paging.root.name])
        return self

    def levels(self, paging: PagingFormat) -> list[Level]:
        """The levels a format walks, root first."""
        assert self.layout is not None
        runs = {field.name: self.layout.run(letter) for letter, field in self.fields.labelled()}
        root = runs[paging.root.name].msb
        ordered = sorted(
            (field for field in self.fields if field.kind is LevelFieldKind.INDEX),
            key=lambda field: -runs[field.name].msb,
        )
        return [
            Level(field.name, runs[field.name].width, runs[field.name].lsb)
            for field in ordered
            if runs[field.name].msb <= root
        ]

    def sign_bit(self, paging: PagingFormat) -> int:
        """The bit the format's linear address must sign-extend: the top bit of its root index."""
        assert self.layout is not None
        letter = next(letter for letter, field in self.fields.labelled() if field is paging.root.get())
        return self.layout.run(letter).msb
