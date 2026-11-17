from __future__ import annotations

from enum import StrEnum


class Access(StrEnum):
    READ = "read"
    WRITE = "write"
    READ_WRITE = "read_write"

    @property
    def words(self) -> str:
        """The access as a document says it of an operand."""
        return {Access.READ: "read", Access.WRITE: "written", Access.READ_WRITE: "read and written"}[self]
