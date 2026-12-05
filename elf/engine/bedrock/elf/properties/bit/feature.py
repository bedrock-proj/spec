"""A program property bit that says what the code of an object does."""

from __future__ import annotations

from pydantic import Field

from bedrock.declaration.tex_text import TexText
from bedrock.elf.properties.bit import Bit


class FeatureBit(Bit):
    """A bit that says what the code of an object does."""

    description: TexText = Field(min_length=1)
