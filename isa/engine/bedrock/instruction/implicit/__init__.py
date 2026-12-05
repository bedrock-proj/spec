"""Implicit instruction access base model and direction enum (D5)."""

from __future__ import annotations

from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field


class Access(StrEnum):
    """Memory or stack access direction of an implicit state touch."""

    READ = "read"
    WRITE = "write"
    READ_WRITE = "read_write"


class ImplicitAccess(BaseModel):
    """Base model for architectural state implicitly accessed by an instruction."""

    model_config = ConfigDict(extra="forbid", arbitrary_types_allowed=True)

    kind: str = Field(min_length=1)
