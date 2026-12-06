"""`relocation.yaml` under `relocations/<name>/`: one relocation type."""

from collections.abc import Sequence
from typing import Literal

from bedrock.declaration.latex_string import LatexString
from bedrock.declaration.main import Declaration
from bedrock.elf.declaration.relocation.calculation_string import RelocationCalculationString
from bedrock.elf.declaration.relocation.place.main import RelocationPlaceDeclaration


class RelocationDeclaration(Declaration):
    """A relocation: its number, the value it writes, how many bits, how it treats overflow, and where it applies.

    `notation` is the operator assembly writes after `@` for it.
    """

    number: int
    description: LatexString
    calculation: RelocationCalculationString
    bits: int | Literal["uleb128", "variable"]
    overflow: Literal["check", "wrap"] | None = None
    signed: bool = False
    notation: str | None = None
    places: Sequence[RelocationPlaceDeclaration] = ()
