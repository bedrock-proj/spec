"""How an instruction accesses FFLAGS: a field FP adds to the declarations of the units that depend on it."""

from __future__ import annotations

from enum import StrEnum
from typing import Annotated, Self

from pydantic import BaseModel, ConfigDict, Field, ValidationInfo, model_validator

from bedrock.errors import LoadError
from bedrock.loader.context import validation
from bedrock.register import role_register
from bedrock.register.role import RegisterRole

# The register whose fields fflags names: the accrued exception flags.
FFLAGS = RegisterRole("fflags")


class FFlagEffect(StrEnum):
    """Effect on one FFLAGS bit. accrued sets the bit when the operation raises its cause and never clears it;
    computed writes a value that the instruction description defines; copied writes the field of the same name of the
    value that the source gives.
    """

    UNCHANGED = "unchanged"
    ACCRUED = "accrued"
    COMPUTED = "computed"
    COPIED = "copied"


class FFlags(BaseModel):
    """read names the FFLAGS fields the instruction reads besides accruing; write gives every field its effect.
    causes gives each accrued field the one line that says when the operation raises its cause, and rules each computed
    field the one line that says what the instruction writes to it. source is the one line that names the value whose
    fields the copied fields take.
    """

    model_config = ConfigDict(extra="forbid")

    read: list[str] | None = None
    write: dict[str, FFlagEffect]
    causes: dict[str, Annotated[str, Field(min_length=1)]] = {}
    rules: dict[str, Annotated[str, Field(min_length=1)]] = {}
    source: Annotated[str, Field(min_length=1)] | None = None

    @model_validator(mode="after")
    def _fields(self, info: ValidationInfo) -> Self:
        context = validation(info)
        if context is None:
            raise ValueError("fflags names the fields of the register whose role is fflags, which a load finds")
        try:
            register = role_register(context.load.registry, FFLAGS)
        except LoadError as error:
            raise ValueError(str(error)) from None
        fields = [field.name for field in register.fields]
        if sorted(self.write) != sorted(fields):
            raise ValueError(f"fflags write names {sorted(self.write)}, not {register.name} fields {sorted(fields)}")
        for lines, effect in ((self.causes, FFlagEffect.ACCRUED), (self.rules, FFlagEffect.COMPUTED)):
            wanted = sorted(name for name, found in self.write.items() if found == effect)
            if sorted(lines) != wanted:
                kind = "causes" if effect == FFlagEffect.ACCRUED else "rules"
                raise ValueError(
                    f"fflags {kind} names {sorted(lines)}; each {effect} field {wanted} has one line and no other field"
                    " has one"
                )
        copied = [name for name, effect in self.write.items() if effect == FFlagEffect.COPIED]
        if bool(copied) != (self.source is not None):
            raise ValueError(f"fflags source is the value of the copied fields {copied}, and only of them")
        if self.read is not None and (
            not self.read or len(set(self.read)) != len(self.read) or not set(self.read) <= set(fields)
        ):
            raise ValueError(f"fflags read names {self.read}, not distinct {register.name} fields {fields}")
        return self
