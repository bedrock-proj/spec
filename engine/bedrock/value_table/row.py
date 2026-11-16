from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class ValueRow(BaseModel):
    """One value of a value table and the names it goes by."""

    model_config = ConfigDict(extra="forbid")

    value: int = Field(ge=0)

    def names(self) -> tuple[str, ...]:
        raise NotImplementedError

    @property
    def number(self) -> int:
        return self.value
