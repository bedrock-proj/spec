from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict

from bedrock.attachment import Attached, Attachment, AttachmentOwnerMixin
from bedrock.value_table import ValueTable
from bedrock.value_table.named import TableValue


class ValueTableOwnerMixin(BaseModel, AttachmentOwnerMixin):
    """A declaration that has value tables: value_tables lists the files <name>.yaml beside its declaration file.

    Each table's path is <declaration path>/<the table's own name>; the fields of the declaration's layouts point
    at them with values.
    """

    model_config = ConfigDict(arbitrary_types_allowed=True)

    value_tables: list[Attached[ValueTable[Any]]] = []

    @property
    def tables(self) -> list[ValueTable[Any]]:
        """The value tables, once the load has read them."""
        return [table.get() for table in self.value_tables]

    def attachments(self) -> list[Attachment]:
        return [Attachment(table.file, ValueTable[TableValue], table.bind) for table in self.value_tables]

    def attached(self) -> list[Any]:
        return self.tables
