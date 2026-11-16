from __future__ import annotations

from enum import StrEnum


class Privilege(StrEnum):
    UNPRIVILEGED = "unprivileged"
    SUPERVISOR = "supervisor"
