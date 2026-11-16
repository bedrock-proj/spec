"""Value tables of layout fields, declared in the declaring element's directory."""

from __future__ import annotations

from bedrock.bit_field import BitField
from bedrock.entity import Entity
from bedrock.errors import LoadError
from bedrock.layout import LayoutMixin
from bedrock.loader.context import LoadContext
from bedrock.value_table import TableValue, ValueTable


def load_field_tables(context: LoadContext, owner: Entity, directory: str, own_file: str) -> None:
    """Every other YAML file in the owner's directory is a value table; its path is <owner path>/<name>."""
    for relative in context.files(directory):
        if relative == own_file:
            continue
        table = context.validate(ValueTable[TableValue], context.read(relative), relative)
        table.register(context, f"{owner.path}/{table.name}")


def check_field_tables(owner: LayoutMixin[BitField], owner_path: str) -> None:
    """Every named value fits its field; the table's own rows do not repeat."""
    if owner.layout is None:
        return
    for letter, field in owner.fields.labelled():
        if field.values is None:
            continue
        table = field.values.get()
        table.check()
        width = owner.layout.run(letter).width
        for row in table.rows:
            if row.value >= 1 << width:
                raise LoadError(f"{row.path}: value {row.value} does not fit {owner_path}#{field.name} ({width} bits)")
