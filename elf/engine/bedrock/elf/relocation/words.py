"""What the relocation tables write for the kinds of place, the widths that are not a number of bits and the overflow
rules, which the engine defines (elf/relocations/words.yaml).
"""

from __future__ import annotations

from typing import Self

from pydantic import model_validator

from bedrock.elf.relocation import Overflow
from bedrock.elf.relocation.place import PlaceWords, WidthWords
from bedrock.elf.words import TableWords
from bedrock.entity import Entity
from bedrock.loader.kind import DeclarationKind


class RelocationWords(Entity):
    description: str
    places: PlaceWords
    widths: WidthWords
    overflows: dict[Overflow, TableWords]

    @model_validator(mode="after")
    def _every_overflow(self) -> Self:
        if set(self.overflows) != set(Overflow):
            raise ValueError(f"overflows gives the words of each overflow rule: {', '.join(Overflow)}")
        return self


RELOCATION_WORDS = DeclarationKind("relocation_words", "relocations/words.yaml", RelocationWords)
