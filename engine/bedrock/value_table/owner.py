from __future__ import annotations

import re
from typing import Annotated, Any

from pydantic import BaseModel, PlainValidator, PrivateAttr

from bedrock.value_table import ValueTable

TABLE_FILE = re.compile(r"[a-z0-9_]+")


def _table_file(value: object) -> str:
    if not isinstance(value, str) or not TABLE_FILE.fullmatch(value):
        raise ValueError(f"value table {value!r} is a file name of lowercase letters, digits and underscores")
    return value


TableFile = Annotated[str, PlainValidator(_table_file)]


class ValueTableOwnerMixin(BaseModel):
    """A declaration that has value tables: value_tables lists the files <name>.yaml beside its declaration file.

    Each table's path is <declaration path>/<the table's own name>; the fields of the declaration's layouts point
    at them with values.
    """

    value_tables: list[TableFile] = []

    _tables: list[ValueTable[Any]] = PrivateAttr(default_factory=list)

    @property
    def tables(self) -> list[ValueTable[Any]]:
        return list(self._tables)
