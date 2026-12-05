"""Floating-point value tables."""

from __future__ import annotations

from bedrock.fp.value_table.condition import FLOAT_CONDITION, FloatConditionTable, Relation
from bedrock.fp.value_table.constant import FloatConstantRow, FloatConstantTable

__all__ = ["FLOAT_CONDITION", "FloatConditionTable", "FloatConstantRow", "FloatConstantTable", "Relation"]
