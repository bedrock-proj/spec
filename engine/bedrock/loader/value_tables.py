"""Value tables of bit fields: each is a table the field's declaration lists, with rows that fit the field."""

from __future__ import annotations

from typing import Any

from bedrock.bits.field import BitField
from bedrock.bits.layout import LayoutMixin
from bedrock.collection import Collection
from bedrock.collection.layout import IN_FILE
from bedrock.entity import Entity
from bedrock.errors import LoadError
from bedrock.loader.context import LoadContext
from bedrock.value_table import ValueTable
from bedrock.value_table.owner import ValueTableOwnerMixin


def check_value_tables(context: LoadContext) -> None:
    """A field's values is a table its own declaration lists, with rows whose values fit the field. Needs resolved
    references.
    """
    checked: set[int] = set()
    for entity in context.registry.all(ValueTableOwnerMixin):
        for layout in _layouts(entity):
            if layout.layout is None:
                continue
            for letter, field in layout.fields.labelled():
                if field.values is not None:
                    _check_values(field, field.values.get(), entity.tables, layout.layout.run(letter).width)
                    checked.add(id(field))
    for entity in context.registry.all(BitField):
        if entity.values is not None and id(entity) not in checked:
            raise LoadError(f"{entity.path}: {entity.values.path} is not a value table its declaration lists")


def _check_values(field: BitField, table: ValueTable[Any], tables: list[Any], width: int) -> None:
    if not any(table is own for own in tables):
        raise LoadError(f"{field.path}: {table.path} is not a value table its declaration lists")
    table.check()
    for row in table.rows:
        if row.value >= 1 << width:
            raise LoadError(f"{row.path}: value {row.value} does not fit {field.path} ({width} bits)")


def _layouts(model: Any) -> list[LayoutMixin[Any]]:
    """The model if it has a layout, and the layouts among its in-file members."""
    found = [model] if isinstance(model, LayoutMixin) else []
    for name in type(model).model_fields:
        value = getattr(model, name)
        if isinstance(value, Collection) and value.layout is IN_FILE:
            for member in value:
                if isinstance(member, Entity):
                    found.extend(_layouts(member))
    return found
