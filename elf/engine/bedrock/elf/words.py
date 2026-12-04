"""What a table of the ELF ABI document writes for a value that the engine defines (a kind, a rule, a width)."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class TableWords(BaseModel):
    """The words a table writes for one value."""

    model_config = ConfigDict(extra="forbid")

    description: str = Field(min_length=1)
