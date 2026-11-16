"""The address of a memory form: segment, base, index and displacement slots, each present or absent."""

from __future__ import annotations

from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field

from bedrock.ref import Ref
from bedrock.register import Register


class Update(StrEnum):
    """Autoupdate of a base or index register. The amount follows from the operand's interpretation width."""

    POST_INC = "post_inc"
    PRE_DEC = "pre_dec"


class FieldRegister(BaseModel):
    """A register the form's field selects."""

    model_config = ConfigDict(extra="forbid")

    field: str
    update: Update | None = None


class FixedRegister(BaseModel):
    """A register the form names by path (SP, PC). SP selects SS and PC selects CS by default."""

    model_config = ConfigDict(extra="forbid", populate_by_name=True)

    target: Ref[Register] = Field(alias="register")
    update: Update | None = None


class Address(BaseModel):
    """No base is a zero base. No segment means the operation default segment, or SS for SP and CS for PC."""

    model_config = ConfigDict(extra="forbid")

    segment: str | None = None
    base: FieldRegister | FixedRegister | None = None
    index: FieldRegister | None = None

    def letters(self) -> set[str]:
        named = [self.segment, getattr(self.base, "field", None), getattr(self.index, "field", None)]
        return {letter for letter in named if letter is not None}

    def check_fields(self, fields: set[str]) -> None:
        missing = self.letters() - fields
        if missing:
            raise ValueError(f"address names fields {sorted(missing)} the form does not have")
