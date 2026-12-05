"""A function of the relocation calculation vocabulary applied to calculations, as a term (U-147)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from bedrock.elf.relocation.calculation.term import Term

if TYPE_CHECKING:
    from bedrock.elf.relocation.calculation import Calculation


@dataclass(frozen=True)
class Call(Term):
    """A function of the vocabulary applied to calculations."""

    name: str
    arguments: tuple[Calculation, ...]
