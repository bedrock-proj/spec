"""The DWARF numbers that no entry assigns, which are reserved (U-163)."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ReservedNumbers:
    """Numbers between or after the entries of the table, which no entry assigns."""
