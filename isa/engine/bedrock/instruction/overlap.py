from __future__ import annotations

from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field

from bedrock.instruction.operand import Lookup, Operand, bind_name
from bedrock.local_name import LocalName


class OverlapRule(StrEnum):
    """Manual Restrictions, Operand overlap: what an encoding whose two operands name the same thing does.

    illegal_instruction raises the opcode space table's operand_relation_event (INVALID_OPERAND_RELATION).
    """

    ILLEGAL_INSTRUCTION = "illegal_instruction"


class Overlap(BaseModel):
    model_config = ConfigDict(extra="forbid", arbitrary_types_allowed=True)

    operands: list[LocalName[Operand]] = Field(min_length=2, max_length=2)
    rule: OverlapRule

    def bind(self, lookup: Lookup) -> None:
        for name in self.operands:
            bind_name(name, lookup, (Operand,), "an operand of this form")
