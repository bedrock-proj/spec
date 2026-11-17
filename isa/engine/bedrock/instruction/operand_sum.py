from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

from bedrock.instruction.operand import Lookup, Operand, bind_name
from bedrock.instruction.operand.immediate import ImmediateOperand
from bedrock.instruction.operand.size import SizeOperand
from bedrock.local_name import LocalName


class OperandSum(BaseModel):
    """Manual Restrictions, Operand sum: the values two unsigned immediates encode add to less than the bit width of
    the operation size that below, the form's size operand, selects. An encoding whose sum is not less raises the
    opcode space table's reserved_value_event (RESERVED_INSTRUCTION_ENCODING).
    """

    model_config = ConfigDict(extra="forbid", arbitrary_types_allowed=True)

    operands: list[LocalName[Operand]] = Field(min_length=2, max_length=2)
    below: LocalName[Operand]

    def bind(self, lookup: Lookup) -> None:
        for name in self.operands:
            operand = bind_name(name, lookup, (ImmediateOperand,), "an immediate operand of this form")
            assert isinstance(operand, ImmediateOperand)
            if operand.signed:
                raise ValueError(f"{name.name} is signed; a sum adds unsigned immediates")
        bind_name(self.below, lookup, (SizeOperand,), "the size operand of this form")
