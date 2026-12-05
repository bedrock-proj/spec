"""A row of the program entry state table (U-164). Each kind of row is in its own module below this one."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

from bedrock.declaration.tex_text import TexText


class EntryProperty(BaseModel):
    """A row of the program entry state table: the name of the property, and what holds for it at the entry."""

    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1)
    description: TexText | None = Field(default=None, min_length=1)
