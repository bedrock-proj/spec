"""The processor-specific section flags that the ABI defines; each other SHF_MASKPROC bit is reserved."""

from __future__ import annotations

from typing import Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

from bedrock.declaration.entity import Entity
from bedrock.declaration.kind import Kind
from bedrock.declaration.tex_text import TexText

# The bits of sh_flags that the gABI reserves for processor-specific semantics (System V gABI, Sections, Figure 4-11,
# https://www.sco.com/developers/gabi/latest/ch4.sheader.html, read 2026-12-03).
SHF_MASKPROC = 0xF000_0000


class SectionFlag(BaseModel):
    """A processor-specific section flag: its name, its bits in sh_flags and what a section with it holds."""

    model_config = ConfigDict(extra="forbid")

    name: str = Field(pattern=r"^SHF_[A-Z0-9_]+$")
    value: int = Field(gt=0)
    description: TexText = Field(min_length=1)

    @model_validator(mode="after")
    def _processor_bits(self) -> Self:
        if self.value & ~SHF_MASKPROC:
            raise ValueError(f"{self.name}: {self.value:#x} has a bit outside SHF_MASKPROC")
        return self


class SectionFlags(Entity):
    """The processor-specific section flags of the ABI."""

    flags: tuple[SectionFlag, ...] = Field(min_length=1)

    @model_validator(mode="after")
    def _distinct(self) -> Self:
        for index, flag in enumerate(self.flags):
            for other in self.flags[:index]:
                if flag.name == other.name:
                    raise ValueError(f"{flag.name} has two entries")
                if flag.value & other.value:
                    raise ValueError(f"{other.name} and {flag.name} share a bit")
        return self


SECTION_FLAGS: Kind[SectionFlags] = Kind(model=SectionFlags, file="section_flags.yaml", required=True)
