"""A bit of the pr_data of a program property. Each kind of bit is in its own module below this one."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

NAME_PATTERN = r"^GNU_PROPERTY_BEDROCK_[A-Z0-9_]+$"


class Bit(BaseModel):
    """A bit of pr_data, by its name."""

    model_config = ConfigDict(extra="forbid")

    name: str = Field(pattern=NAME_PATTERN)
