"""Page tables (manual 7.2-7.5): one hierarchy of levels, the descriptors every level uses, and the paging formats.

A paging format differs from another only in the level its walk starts at (LA45 at L3, LA56 at L4). A walk reads one
descriptor per level: a leaf descriptor ends it at a physical frame, a table-pointer descriptor continues it into the
next table object.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from typing import Self

from pydantic import BaseModel, ConfigDict, Field, NonNegativeInt, model_validator

from bedrock.bits import FieldRun
from bedrock.bits.field import BitField
from bedrock.bits.layout import LayoutMixin
from bedrock.collection import Collection, NamedByKeyMixin
from bedrock.entity import Entity
from bedrock.errors import LoadError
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


class DescriptorSelector(BaseModel):
    """The field that tells the descriptor layouts apart, and the value of it that picks this layout."""

    model_config = ConfigDict(extra="forbid")

    field: LocalName[BitField]
    value: NonNegativeInt


class Descriptor(Entity, LayoutMixin[BitField], NamedByKeyMixin):
    """One 64-bit page-table entry layout; _ marks bits that must be zero. selector picks the layout."""

    description: str
    selector: DescriptorSelector

    @model_validator(mode="after")
    def _selector(self) -> Self:
        self.bind(self.selector.field)
        if self.selector.value >> self.run(self.selector.field.get()).width:
            raise ValueError(f"selector value {self.selector.value} does not fit field {self.selector.field.name}")
        return self

    def bind(self, name: LocalName[BitField]) -> None:
        """Resolves a name of one of this layout's fields."""
        found = next((field for field in self.fields if field.name == name.name), None)
        if found is None:
            raise ValueError(f"no field {name.name}")
        name.bind(found)

    def run(self, field: BitField) -> FieldRun:
        """The bits of one of this layout's fields."""
        assert self.layout is not None
        return self.layout.run(next(letter for letter, member in self.fields.labelled() if member is field))


class LeafDescriptor(Descriptor):
    """Ends the walk: frame is the field that gives the physical frame of the page."""

    frame: LocalName[BitField]

    @model_validator(mode="after")
    def _frame(self) -> Self:
        self.bind(self.frame)
        return self


class TableDescriptor(Descriptor):
    """Continues the walk: next_table is the field that gives the physical base of the next table object."""

    next_table: LocalName[BitField]

    @model_validator(mode="after")
    def _next_table(self) -> Self:
        self.bind(self.next_table)
        return self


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
    each level from the highest, then the offset. root is the control register field that gives the physical frame
    of the root table object.
    """

    description: str
    root: Ref[BitField]
    formats: Collection[Name[CollectionScope], PagingFormat] = Field(default_factory=lambda: Collection((), ()))
    descriptors: Collection[Name[CollectionScope], LeafDescriptor | TableDescriptor] = Field(
        default_factory=lambda: Collection((), ())
    )

    @model_validator(mode="after")
    def _roots(self) -> Self:
        indices = {field.name: field for field in self.fields if field.kind is LevelFieldKind.INDEX}
        for paging in self.formats:
            if paging.root.name not in indices:
                raise ValueError(f"{paging.name}: root {paging.root.name} is not an index field")
            paging.root.bind(indices[paging.root.name])
        return self

    def leaf(self) -> LeafDescriptor:
        """The descriptor layout that ends a walk."""
        return _one(self, [found for found in self.descriptors if isinstance(found, LeafDescriptor)], "leaf")

    def table_pointer(self) -> TableDescriptor:
        """The descriptor layout that continues a walk."""
        return _one(self, [found for found in self.descriptors if isinstance(found, TableDescriptor)], "table-pointer")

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


def _one[D: Descriptor](table: PageTable, found: list[D], kind: str) -> D:
    if len(found) != 1:
        raise LoadError(f"{table.path}: the walk needs one {kind} descriptor layout, not {len(found)}")
    return found[0]
