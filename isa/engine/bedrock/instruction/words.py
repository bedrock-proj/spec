"""Instruction flag-effect wording declarations (`isa/instructions/words.yaml`, Q3, D15)."""

from __future__ import annotations

from enum import StrEnum
from typing import Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

from bedrock.declaration.entity import Entity
from bedrock.declaration.tex_text import TexText


class FlagEffect(StrEnum):
    """Per-flag write effect categories declared by instructions."""

    ZERO = "zero"
    ONE = "one"
    UNCHANGED = "unchanged"
    ACCRUED = "accrued"
    COMPUTED = "computed"
    COPIED = "copied"


class FlagEffectWord(BaseModel):
    """Declared symbol and reader wording for one `FlagEffect`."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    symbol: str = Field(min_length=1)
    meaning: TexText = Field(min_length=1)


class InstructionWords(Entity):
    """Declared wording for FLAGS and FFLAGS effect blocks in instruction specifications."""

    not_affected: TexText = Field(min_length=1)
    flag_effects: dict[FlagEffect, FlagEffectWord]

    @model_validator(mode="after")
    def _require_all_effects(self) -> Self:
        missing = [effect.value for effect in FlagEffect if effect not in self.flag_effects]
        if missing:
            raise ValueError(f"instruction words missing flag_effects entries: {missing}")
        return self

    def word_for(self, effect: FlagEffect) -> FlagEffectWord:
        """Return the declared symbol and meaning for `effect`."""
        return self.flag_effects[effect]
