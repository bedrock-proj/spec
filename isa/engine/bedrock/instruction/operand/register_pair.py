from __future__ import annotations

from typing import Literal

from bedrock.instruction.operand import Access, Operand, Width
from bedrock.instruction.operand.constraint import ValueConstraintMixin
from bedrock.ref import Ref
from bedrock.register.group import RegisterGroup


class RegisterPairOperand(Operand, ValueConstraintMixin):
    """Field value n selects the canonical pair of the group's registers encoded 2n and 2n+1 (PAIRn, FPAIRn)."""

    kind: Literal["register_pair"]
    group: Ref[RegisterGroup]
    access: Access
    width: Width | None = None
