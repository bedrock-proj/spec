from __future__ import annotations

from enum import StrEnum
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field

from bedrock.local_name import LOCAL_NAME


class FlagEffect(StrEnum):
    """Effect on one FLAGS bit. computed means the instruction body in Sail supplies the value."""

    ZERO = "zero"
    ONE = "one"
    UNCHANGED = "unchanged"
    COMPUTED = "computed"


class ConditionRead(BaseModel):
    """The instruction reads the FLAGS bits that the condition its operand selects tests."""

    model_config = ConfigDict(extra="forbid")

    # The name of the condition operand in every form of the instruction.
    condition: str = Field(pattern=LOCAL_NAME.pattern)


class Flags(BaseModel):
    """How an instruction accesses FLAGS. read names FLAGS fields, or the condition operand whose condition gives
    them; absent, the instruction does not read FLAGS. write gives every FLAGS field its effect. rules gives each
    computed field the one line that says what the instruction writes to it.
    """

    model_config = ConfigDict(extra="forbid", arbitrary_types_allowed=True)

    read: list[str] | ConditionRead | None = None
    write: dict[str, FlagEffect]
    rules: dict[str, Annotated[str, Field(min_length=1)]] = {}

    @property
    def writes(self) -> bool:
        return any(effect != FlagEffect.UNCHANGED for effect in self.write.values())
