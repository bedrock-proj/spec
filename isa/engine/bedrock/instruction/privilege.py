"""Execution privilege levels for ISA instructions."""

from __future__ import annotations

from enum import StrEnum


class Privilege(StrEnum):
    """Processor privilege required to execute an instruction."""

    UNPRIVILEGED = "unprivileged"
    SUPERVISOR = "supervisor"
