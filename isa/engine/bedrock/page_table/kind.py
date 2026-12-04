"""The page-table kind: page_table/page_table.yaml declares the hierarchy; its value tables are beside it."""

from __future__ import annotations

from bedrock.bits import BYTE
from bedrock.ea.address import ADDRESS_BITS
from bedrock.errors import LoadError
from bedrock.loader.context import LoadContext
from bedrock.loader.kind import DeclarationKind
from bedrock.page_table import DESCRIPTOR_BYTES, LevelFieldKind, PageTable
from bedrock.unit import Unit
from bedrock.value_table import ValueTable


class PageTableKind(DeclarationKind[Unit, PageTable]):
    def check(self, context: LoadContext, unit: Unit, table: PageTable) -> None:
        _check_linear(table)
        for descriptor in table.descriptors:
            if descriptor.layout is None or descriptor.layout.width != DESCRIPTOR_BYTES * BYTE:
                raise LoadError(f"{descriptor.path}: a descriptor has a {DESCRIPTOR_BYTES * BYTE}-bit layout")
        _check_walk(table)
        _check_selectors(context, table)


def _check_linear(table: PageTable) -> None:
    """From bit 63 down: one sign field, the index fields, then one offset field ending at bit 0."""
    if table.layout is None or table.layout.width != ADDRESS_BITS or table.layout.reserved_mask:
        raise LoadError(f"{table.path}: the linear address is {ADDRESS_BITS} bits of fields")
    kinds = dict(table.fields.labelled())
    order = [kinds[run.letter].kind for run in table.layout.runs]
    if (
        len(order) < 3
        or order[0] is not LevelFieldKind.SIGN
        or order[-1] is not LevelFieldKind.OFFSET
        or any(kind is not LevelFieldKind.INDEX for kind in order[1:-1])
    ):
        raise LoadError(f"{table.path}: the linear address is a sign field, index fields and an offset field")


def _check_walk(table: PageTable) -> None:
    """One leaf and one table-pointer layout that their selectors tell apart, and the frame of a leaf starts at the
    offset width of an L1 leaf.
    """
    leaf, pointer = table.leaf(), table.table_pointer()
    if (leaf.selector.field.name, leaf.selector.value) == (pointer.selector.field.name, pointer.selector.value):
        raise LoadError(
            f"{pointer.path}: selector {pointer.selector.field.name} = {pointer.selector.value} also picks {leaf.path}"
        )
    assert table.layout is not None
    offset = next(
        table.layout.run(letter).width
        for letter, field in table.fields.labelled()
        if field.kind is LevelFieldKind.OFFSET
    )
    frame = leaf.run(leaf.frame.get())
    if frame.lsb != offset:
        raise LoadError(f"{leaf.path}: the frame starts at bit {frame.lsb}, not at the L1 leaf offset width {offset}")


def _check_selectors(context: LoadContext, table: PageTable) -> None:
    """Every value of the table the selectors are in names exactly one format."""
    if not len(table.formats):
        return
    rows = [paging.selector.get() for paging in table.formats]
    values = next(entity for entity in context.registry.all(ValueTable) if rows[0] in entity.rows)
    for paging, row in zip(table.formats, rows, strict=True):
        if row not in values.rows:
            raise LoadError(f"{paging.path}: {row.path} is not in {values.path}")
        if rows.count(row) > 1:
            raise LoadError(f"{paging.path}: another format also has selector {row.path}")
    for row in values.rows:
        if row not in rows:
            raise LoadError(f"{row.path}: no paging format has this selector")


PAGE_TABLE = PageTableKind("page_table", "page_table/page_table.yaml", PageTable)
