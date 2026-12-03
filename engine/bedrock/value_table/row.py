from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

from bedrock.key.name import NamesMixin


class ValueRow(BaseModel, NamesMixin):
    """One value of a value table and the names it goes by."""

    model_config = ConfigDict(extra="forbid")

    value: int = Field(ge=0)

    @property
    def number(self) -> int:
        return self.value
