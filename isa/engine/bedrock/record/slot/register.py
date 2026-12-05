"""Record slot holding one named or implicitly named `Register` (D5)."""

from __future__ import annotations

from typing import Self

from pydantic import ConfigDict, model_validator
from pydantic import Field as PydanticField

from bedrock.declaration.path import is_identifier
from bedrock.declaration.reference import Ref
from bedrock.record.slot import RecordSlot
from bedrock.register import Register


class RegisterSlot(RecordSlot):
    """Single-register slot inside a `Record`, optionally renamed via `name`."""

    model_config = ConfigDict(extra="forbid", arbitrary_types_allowed=True, populate_by_name=True)

    name: str | None = None
    target: Ref[Register] = PydanticField(alias="register")

    @model_validator(mode="after")
    def _valid_name(self) -> Self:
        if self.name is not None and not is_identifier(self.name):
            raise ValueError(f"register slot name must be an identifier, got {self.name!r}")
        return self
