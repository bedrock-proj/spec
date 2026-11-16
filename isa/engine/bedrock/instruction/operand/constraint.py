from __future__ import annotations

from enum import StrEnum
from typing import Self

from pydantic import BaseModel, model_validator

from bedrock.value_set import ValueSet


class ConstraintReason(StrEnum):
    """Why an encoding leaves operand values out (manual Restrictions, reason)."""

    INVALID_DESTINATION = "invalid_destination"
    INVALID_SOURCE = "invalid_source"
    RESERVED_VECTOR_ELEMENT_TYPE = "reserved_vector_element_type"
    RESERVED_VECTOR_COMPARISON_CONDITION = "reserved_vector_comparison_condition"
    MEMORY_OPERAND_REQUIRED = "memory_operand_required"
    USER_SOURCE_MEMORY_REQUIRED = "user_source_memory_required"
    CONDITION_TRUE_FALSE_RECLAIMED = "condition_true_false_reclaimed"
    CONDITION_FALSE_RECLAIMED = "condition_false_reclaimed"
    MEMORY_ORDER_RESERVED_RECLAIMED = "memory_order_reserved_reclaimed"
    CANONICAL_FORM_RECLAIM = "canonical_form_reclaim"
    IMMEDIATE_WIDER_THAN_OPERATION_SIZE = "immediate_wider_than_operation_size"
    ZERO_IMMEDIATE_RECLAIMED = "zero_immediate_reclaimed"


class ValueConstraintMixin(BaseModel):
    """The values an encoding takes for this operand: only allowed, or all but excluded; reason says why."""

    allowed: ValueSet | None = None
    excluded: ValueSet | None = None
    reason: ConstraintReason | None = None

    @model_validator(mode="after")
    def _one_constraint(self) -> Self:
        if self.allowed is not None and self.excluded is not None:
            raise ValueError("an operand takes allowed or excluded, not both")
        if self.reason is not None and self.allowed is None and self.excluded is None:
            raise ValueError("reason explains allowed or excluded values")
        return self
