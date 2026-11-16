from __future__ import annotations

from enum import StrEnum


class Access(StrEnum):
    READ = "read"
    WRITE = "write"
    READ_WRITE = "read_write"
