"""Repeat-prefix capability metadata for ISA instructions (U-113)."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class Repeat(BaseModel):
    """Whether an instruction can execute under `REPcc` and what result value `REPcc` observes."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    rep: bool
    repcc_observes: str | None = Field(default=None, min_length=1)
