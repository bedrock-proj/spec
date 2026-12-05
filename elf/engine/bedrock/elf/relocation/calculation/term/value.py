"""A value of the relocation calculation vocabulary, as a term (U-147)."""

from __future__ import annotations

from dataclasses import dataclass

from bedrock.elf.relocation.calculation.term import Term


@dataclass(frozen=True)
class Value(Term):
    """A value of the vocabulary."""

    name: str
