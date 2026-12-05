"""`PageTable`, paging formats, descriptors, and walk geometry validation (D5, D7, Q9)."""

from __future__ import annotations

from abc import ABC
from dataclasses import dataclass
from typing import Annotated, Any, Self

from pydantic import BaseModel, ConfigDict, field_validator, model_validator
from pydantic import Field as PydanticField

from bedrock.declaration.collection import Collection, collection_from_mapping, empty_collection
from bedrock.declaration.entity import Entity
from bedrock.declaration.error import LoadError
from bedrock.declaration.key import Name
from bedrock.declaration.path import Path
from bedrock.declaration.reference import LocalName, Ref
from bedrock.declaration.specification import Spec
from bedrock.layout import Layout, LayoutMixin
from bedrock.layout.field import Field
from bedrock.page_table.field.index import IndexField
from bedrock.page_table.field.offset import OffsetField
from bedrock.page_table.field.sign import SignField
from bedrock.page_table.level import Level
from bedrock.size import BYTE
from bedrock.value_table import Row, ValueTable

AddressFieldUnion = Annotated[SignField | IndexField | OffsetField, PydanticField(discriminator="kind")]


def _bind_layout_field[F: Field](layout: Layout[F], local: LocalName[F]) -> F:
    found = next((field for field in layout.fields if field.identity == local.name), None)
    if found is None:
        raise ValueError(f"no field {local.name!r} in layout")
    local.bind(found)
    return found


class DescriptorSelector(BaseModel):
    """Discriminator field and value selecting a descriptor layout."""

    model_config = ConfigDict(extra="forbid")

    field: LocalName[Field]
    value: int = PydanticField(ge=0)


class Descriptor(Entity, LayoutMixin[Field], ABC):
    """Abstract base for page-table entry descriptor layouts."""

    selector: DescriptorSelector

    def __new__(cls, *args: object, **kwargs: object) -> Self:
        if cls is Descriptor:
            raise TypeError("Descriptor is abstract and must be subclassed")
        return super().__new__(cls)

    @model_validator(mode="after")
    def _bind_selector(self) -> Self:
        if self.layout is None:
            raise ValueError(f"descriptor {self.name!r} must declare a layout")
        field = _bind_layout_field(self.layout, self.selector.field)
        if self.selector.value >= 1 << field.width:
            raise ValueError(
                f"selector value {self.selector.value} does not fit {field.width}-bit field {field.identity!r}"
            )
        return self

    @property
    def is_architectural_name(self) -> bool:
        return self.identifier is None


class LeafDescriptor(Descriptor):
    """Descriptor terminating a page-table walk at a physical page frame."""

    frame: LocalName[Field]

    @model_validator(mode="after")
    def _bind_frame(self) -> Self:
        assert self.layout is not None
        _bind_layout_field(self.layout, self.frame)
        return self


class TableDescriptor(Descriptor):
    """Descriptor continuing a page-table walk into the next table object."""

    next_table: LocalName[Field]

    @model_validator(mode="after")
    def _bind_next_table(self) -> Self:
        assert self.layout is not None
        _bind_layout_field(self.layout, self.next_table)
        return self


DescriptorUnion = LeafDescriptor | TableDescriptor


class PagingFormat(Entity):
    """Named paging mode (`LA45`, `LA56`) starting its walk at `root` index field."""

    root: LocalName[IndexField]
    selector: Ref[Row]

    @property
    def is_architectural_name(self) -> bool:
        return True


@dataclass(frozen=True)
class AddressCell:
    """Bit field slice shown inside a `BedrockPageWalk` address bar."""

    name: str
    msb: int
    lsb: int


@dataclass(frozen=True)
class PageWalkData:
    """Pure bit-range and architectural label data for a `BedrockPageWalk` diagram (D7, Contract 2)."""

    paging: PagingFormat
    bits: int
    linear: tuple[AddressCell, ...]
    levels: tuple[Level, ...]
    physical: tuple[AddressCell, ...]
    root_label: str
    pointer_label: str
    leaf_label: str


def _build_descriptor(key: str, body: dict[str, Any]) -> Descriptor:
    payload: dict[str, Any] = (
        {"identifier": key, **body} if "name" in body and "identifier" not in body else {"name": key, **body}
    )
    if "frame" in body and "next_table" not in body:
        return LeafDescriptor.model_validate(payload)
    if "next_table" in body and "frame" not in body:
        return TableDescriptor.model_validate(payload)
    raise ValueError(f"descriptor {key!r} must declare exactly one of 'frame' or 'next_table'")


def _parse_descriptors(raw: object) -> Collection[Name, Descriptor]:
    return collection_from_mapping(
        raw,
        section="descriptors",
        element_type=Descriptor,
        source_file="page_table.yaml",
        build=_build_descriptor,
    )


def _parse_formats(raw: object) -> Collection[Name, PagingFormat]:
    return collection_from_mapping(
        raw,
        section="formats",
        element_type=PagingFormat,
        source_file="page_table.yaml",
    )


class PageTable(Entity, LayoutMixin[AddressFieldUnion]):
    """Page-table hierarchy declaration (`page_table/page_table.yaml`, D5, D7)."""

    root: Ref[Field]
    formats: Collection[Name, PagingFormat] = PydanticField(
        default_factory=lambda: empty_collection("formats", PagingFormat)
    )
    descriptors: Collection[Name, Descriptor] = PydanticField(
        default_factory=lambda: empty_collection("descriptors", Descriptor)
    )

    @field_validator("descriptors", mode="before")
    @classmethod
    def _coerce_descriptors(cls, raw: object) -> Collection[Name, Descriptor]:
        return _parse_descriptors(raw)

    @field_validator("formats", mode="before")
    @classmethod
    def _coerce_formats(cls, raw: object) -> Collection[Name, PagingFormat]:
        return _parse_formats(raw)

    @model_validator(mode="after")
    def _bind_format_roots(self) -> Self:
        if self.layout is None:
            raise ValueError(f"page table {self.name!r} must declare a linear-address layout")
        indices = {field.identity: field for field in self.layout.fields if isinstance(field, IndexField)}
        for paging in self.formats:
            if paging.root.name not in indices:
                raise ValueError(f"paging format {paging.name!r}: root {paging.root.name!r} is not an index field")
            paging.root.bind(indices[paging.root.name])
        return self

    @property
    def is_architectural_name(self) -> bool:
        return self.identifier is None

    @property
    def descriptor_bytes(self) -> int:
        """Byte size of one page-table entry derived from its leaf descriptor layout (Q9)."""
        layout = self.leaf().layout
        assert layout is not None
        return layout.width // BYTE

    def register_members(self, spec: Spec) -> None:
        """Register linear-address fields, paging formats, descriptors, and descriptor fields."""
        self.register_fields(spec)
        for paging in self.formats:
            paging.bind_location(self.path.member(paging.identity), self.source_file, self.owner_path)
            spec.register(paging)
        for descriptor in self.descriptors:
            descriptor.bind_location(self.path.member(descriptor.identity), self.source_file, self.owner_path)
            spec.register(descriptor)
            descriptor.register_fields(spec)

    def leaf(self) -> LeafDescriptor:
        """Return the unique leaf descriptor layout."""
        return self._unique_descriptor(LeafDescriptor, "leaf")

    def table_pointer(self) -> TableDescriptor:
        """Return the unique table-pointer descriptor layout."""
        return self._unique_descriptor(TableDescriptor, "table-pointer")

    def _unique_descriptor[D: Descriptor](self, kind: type[D], label: str) -> D:
        found = [desc for desc in self.descriptors if isinstance(desc, kind)]
        if len(found) != 1:
            raise LoadError(f"{self.path}: expected one {label} descriptor layout, found {len(found)}")
        return found[0]

    def levels(self, paging: PagingFormat) -> tuple[Level, ...]:
        """Return walk levels for `paging` ordered from root level down to L1."""
        assert self.layout is not None
        root_msb = paging.root.target.bits.msb
        desc_bytes = self.descriptor_bytes
        index_fields = [
            field for field in self.layout.fields if isinstance(field, IndexField) and field.bits.msb <= root_msb
        ]
        index_fields.sort(key=lambda field: -field.bits.msb)
        return tuple(
            Level(
                name=field.identity,
                index_bits=field.width,
                leaf_offset_bits=field.bits.lsb,
                descriptor_bytes=desc_bytes,
            )
            for field in index_fields
        )

    def sign_bit(self, paging: PagingFormat) -> int:
        """Return bit index sign-extended by canonical addresses in `paging`."""
        return paging.root.target.bits.msb

    def deepest_levels(self) -> tuple[tuple[Level, Path], ...]:
        """Return `(Level, IndexField.path)` pairs across the deepest configured paging format."""
        assert self.layout is not None
        deepest = max(self.formats, key=lambda paging: len(self.levels(paging)))
        paths = {field.identity: field.path for field in self.layout.fields}
        return tuple((level, paths[level.name]) for level in self.levels(deepest))

    def walk_data(self, paging: PagingFormat, spec: Spec, address_bits: int) -> PageWalkData:
        """Return pure bit-slice and label metadata to render a `BedrockPageWalk` diagram."""
        assert self.layout is not None
        sign = self.sign_bit(paging)
        linear_cells: list[AddressCell] = []
        for _, field in self.layout.labelled():
            if isinstance(field, SignField):
                linear_cells.append(AddressCell(field.name, field.bits.msb, sign + 1))
            elif field.bits.msb <= sign:
                linear_cells.append(AddressCell(field.name, field.bits.msb, field.bits.lsb))
        linear_cells.sort(key=lambda cell: -cell.msb)

        levels = self.levels(paging)
        leaf = self.leaf()
        pointer = self.table_pointer()
        frame = leaf.frame.target
        next_table = pointer.next_table.target
        offset_cell = linear_cells[-1]
        physical = (
            AddressCell(frame.name, frame.bits.msb, frame.bits.lsb),
            AddressCell(offset_cell.name, levels[-1].leaf_offset_bits - 1, 0),
        )
        root_field = self.root.target
        root_parent = spec.get(root_field.path.parent) if root_field.path.parent is not None else None
        root_label = f"{root_parent.display_name}.{root_field.display_name}" if root_parent else root_field.display_name
        return PageWalkData(
            paging=paging,
            bits=address_bits,
            linear=tuple(linear_cells),
            levels=levels,
            physical=physical,
            root_label=root_label,
            pointer_label=f"{pointer.selector.field.name} = {pointer.selector.value}: {next_table.name}",
            leaf_label=f"{leaf.selector.field.name} = {leaf.selector.value}: {frame.name}",
        )

    def check(self, spec: Spec, *, address_bits: int, descriptor_bits: int) -> None:
        """Verify linear layout, descriptor widths, selector consistency, and format table bijection."""
        self._check_linear(address_bits)
        for descriptor in self.descriptors:
            assert descriptor.layout is not None
            if descriptor.layout.width != descriptor_bits:
                raise LoadError(
                    f"{descriptor.path}: descriptor layout is {descriptor.layout.width} bits, "
                    f"expected {descriptor_bits}"
                )
            descriptor.layout.check_value_tables()
        self._check_walk()
        self._check_selectors(spec)

    def _check_linear(self, address_bits: int) -> None:
        assert self.layout is not None
        if self.layout.width != address_bits or not self.layout.pattern.bits.isalpha():
            raise LoadError(f"{self.path}: linear address layout must cover {address_bits} contiguous field bits")
        fields = list(self.layout.fields)
        if (
            len(fields) < 3
            or not isinstance(fields[0], SignField)
            or not isinstance(fields[-1], OffsetField)
            or any(not isinstance(field, IndexField) for field in fields[1:-1])
        ):
            raise LoadError(f"{self.path}: linear address fields must be [sign, index+, offset]")

    def _check_walk(self) -> None:
        assert self.layout is not None
        leaf = self.leaf()
        pointer = self.table_pointer()
        if (leaf.selector.field.name, leaf.selector.value) == (pointer.selector.field.name, pointer.selector.value):
            raise LoadError(
                f"{pointer.path}: selector {pointer.selector.field.name}={pointer.selector.value} "
                f"collides with {leaf.path}"
            )
        offset_field = next(field for field in self.layout.fields if isinstance(field, OffsetField))
        frame_lsb = leaf.frame.target.bits.lsb
        if frame_lsb != offset_field.width:
            raise LoadError(f"{leaf.path}: frame starts at bit {frame_lsb}, expected offset width {offset_field.width}")

    def _check_selectors(self, spec: Spec) -> None:
        if not self.formats:
            return
        rows = [paging.selector.target for paging in self.formats]
        first_parent = self.formats[0].selector.path.parent
        if first_parent is None:
            raise LoadError(f"{self.formats[0].path}: selector has no parent value table")
        table = spec.get(first_parent)
        if not isinstance(table, ValueTable):
            raise LoadError(f"{self.formats[0].path}: selector parent {first_parent} is not a ValueTable")
        for paging, row in zip(self.formats, rows, strict=True):
            if row not in table.rows:
                raise LoadError(f"{paging.path}: {row.path} is not in {table.path}")
            if rows.count(row) > 1:
                raise LoadError(f"{paging.path}: duplicate selector {row.path}")
        for row in table.rows:
            if row not in rows:
                raise LoadError(f"{row.path}: no paging format uses selector")
