"""The integer 0, as a term of a relocation calculation (U-147)."""

from __future__ import annotations

from dataclasses import dataclass

from bedrock.elf.relocation.calculation.term import Term


@dataclass(frozen=True)
class Zero(Term):
    """The integer 0."""
