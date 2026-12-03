from __future__ import annotations

from typing import Any, Self

from pydantic import BaseModel, ConfigDict, Field, GetCoreSchemaHandler, model_validator
from pydantic_core import core_schema

from bedrock.instruction.operand import Operand
from bedrock.local_name import LocalName


class ComputedResult:
    """REPcc observes the result the instruction body in Sail computes, not an operand. Written computed."""

    WRITTEN = "computed"

    def __repr__(self) -> str:
        return "ComputedResult"

    @classmethod
    def __get_pydantic_core_schema__(cls, source: Any, handler: GetCoreSchemaHandler) -> core_schema.CoreSchema:
        def make(value: str) -> ComputedResult:
            if value != cls.WRITTEN:
                raise ValueError(f"not {cls.WRITTEN}")
            return COMPUTED

        return core_schema.no_info_after_validator_function(make, core_schema.str_schema())


COMPUTED = ComputedResult()


class Repeat(BaseModel):
    """Repeat eligibility. repcc_observes is absent when the instruction is not REPcc eligible."""

    model_config = ConfigDict(extra="forbid", arbitrary_types_allowed=True)

    rep: bool
    repcc_observes: ComputedResult | LocalName[Operand] | None = Field(default=None, union_mode="left_to_right")

    @model_validator(mode="after")
    def _repcc_needs_rep(self) -> Self:
        if self.repcc_observes is not None and not self.rep:
            raise ValueError("REPcc eligible needs REP eligible: repcc_observes needs rep true")
        return self
