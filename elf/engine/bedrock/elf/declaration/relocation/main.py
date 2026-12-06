"""`relocation.yaml` under `relocations/<name>/`: one relocation type."""

from collections.abc import Sequence
from typing import Annotated, Literal

from pydantic import Discriminator, Tag

from bedrock.declaration.directory import DirectoryDeclaration
from bedrock.declaration.latex_string import LatexString
from bedrock.elf.declaration.relocation.calculation_string import RelocationCalculationString
from bedrock.elf.declaration.relocation.place import RelocationPlaceDeclaration


def _written(value: object) -> str:
    return "word" if isinstance(value, str) else "place"


class RelocationDeclaration(DirectoryDeclaration):
    """A relocation: its number, the value it writes, how many bits, how it treats overflow, and where it applies: in
    `data`, on another `relocation`, or on an instruction.

    `notation` is the operator assembly writes after `@` for it.
    """

    FILE = "relocation.yaml"

    number: int
    description: LatexString
    calculation: RelocationCalculationString
    bits: int | Literal["uleb128", "variable"]
    overflow: Literal["check", "wrap"] | None = None
    signed: bool = False
    notation: str | None = None
    # YAML writes a word as a string and an instruction place as a mapping.
    places: Sequence[
        Annotated[
            Annotated[Literal["data", "relocation"], Tag("word")] | Annotated[RelocationPlaceDeclaration, Tag("place")],
            Discriminator(_written),
        ]
    ] = ()
