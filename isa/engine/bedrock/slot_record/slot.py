from __future__ import annotations

from typing import Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

from bedrock.loader.registry import Registry
from bedrock.ref import Ref
from bedrock.register import Register
from bedrock.register.range import RegisterRange
from bedrock.value_set import RelativeName


class RegisterSlot(BaseModel):
    """A register, or a range of registers of one group, each in its own slot unit.

    A unit is named after its register; a slot of one register may name its unit (SAVED_PC).
    """

    model_config = ConfigDict(extra="forbid", arbitrary_types_allowed=True, populate_by_name=True)

    name: RelativeName | None = None
    target: Ref[Register] | None = Field(default=None, alias="register")
    registers: RegisterRange | None = None
    align: int | None = Field(default=None, gt=0)

    @model_validator(mode="after")
    def _one(self) -> Self:
        if (self.target is None) == (self.registers is None):
            raise ValueError("a register slot names a register or a range of registers")
        if self.name is not None and self.registers is not None:
            raise ValueError("a range of registers takes the registers' names")
        return self

    def expand(self, registry: Registry) -> list[Register]:
        """Needs resolved references."""
        if self.target is not None:
            return [self.target.get()]
        assert self.registers is not None
        return self.registers.expand(registry)
