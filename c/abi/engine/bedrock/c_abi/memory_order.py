"""The C atomic memory order mapping (U-156): for each C order, the instruction order of an atomic instruction and the
sequences of a load, a store and a thread fence.
"""

from __future__ import annotations

from typing import Literal, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

from bedrock.entity import Entity
from bedrock.instruction import Instruction
from bedrock.loader.kind import DeclarationKind
from bedrock.ref import Ref
from bedrock.value_table.named import TableValue

type COrder = Literal["relaxed", "consume", "acquire", "release", "acq_rel", "seq_cst"]
C_ORDERS: tuple[str, ...] = ("relaxed", "consume", "acquire", "release", "acq_rel", "seq_cst")

# A step of a sequence: the access of the C operation itself, or an instruction.
type Step = Literal["access"] | Ref[Instruction]


class OrderLowering(BaseModel):
    """A load or a store sequence that the C order does not allow is None."""

    model_config = ConfigDict(extra="forbid")

    instruction_order: Ref[TableValue]
    load: list[Step] | None
    store: list[Step] | None
    fence: list[Ref[Instruction]]


class COrders(Entity):
    description: str
    orders: dict[COrder, OrderLowering] = Field(min_length=1)

    @model_validator(mode="after")
    def _every_order(self) -> Self:
        if tuple(self.orders) != C_ORDERS:
            raise ValueError(f"orders are {', '.join(C_ORDERS)}, in that order")
        return self


MEMORY_ORDERS = DeclarationKind("memory_orders", "memory_order.yaml", COrders)
