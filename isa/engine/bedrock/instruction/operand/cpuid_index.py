"""CPUID leaf index selector operand."""

from __future__ import annotations

from typing import Literal

from bedrock.cpuid.leaf import CpuidLeaf
from bedrock.declaration.reference import Ref
from bedrock.instruction.operand import Operand


class CpuidIndexOperand(Operand):
    """Operand selecting a dynamic index within a declared `CpuidLeaf`."""

    kind: Literal["cpuid_index"] = "cpuid_index"
    leaf: Ref[CpuidLeaf]

    def payload_notation(self, bits: int) -> str:
        return f"imm{bits}"
