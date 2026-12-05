"""VECTOR instruction operand extensions."""

from __future__ import annotations

from bedrock.vector.instruction.operand import DisplacementOperand
from bedrock.vector.instruction.operand.address import AddressOperand

__all__ = ["AddressOperand", "DisplacementOperand"]
