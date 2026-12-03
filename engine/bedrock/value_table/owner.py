from __future__ import annotations

from typing import Any

from pydantic import BaseModel, PrivateAttr

from bedrock.attachment import AttachedFile, Attachment, AttachmentOwnerMixin
from bedrock.value_table import ValueTable
from bedrock.value_table.named import TableValue


class ValueTableOwnerMixin(BaseModel, AttachmentOwnerMixin):
    """A declaration that has value tables: value_tables lists the files <name>.yaml beside its declaration file.

    Each table's path is <declaration path>/<the table's own name>; the fields of the declaration's layouts point
    at them with values.
    """

    value_tables: list[AttachedFile] = []

    _tables: list[ValueTable[Any]] = PrivateAttr(default_factory=list)

    @property
    def tables(self) -> list[ValueTable[Any]]:
        return list(self._tables)

    def attachments(self) -> list[Attachment]:
        return [Attachment(file, ValueTable[TableValue], self._tables.append) for file in self.value_tables]

    def attached(self) -> list[Any]:
        return self.tables
