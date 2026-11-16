from __future__ import annotations

from enum import StrEnum
from typing import Literal, Self

from pydantic import model_validator

from bedrock.ea.form import EaForm
from bedrock.ea.profile import EaProfile
from bedrock.instruction.operand import Access, Operand, Width
from bedrock.instruction.operand.constraint import ConstraintReason
from bedrock.ref import Ref


class EaRole(StrEnum):
    """value reads or writes the operand; address uses the calculated address; control_target is a jump target."""

    VALUE = "value"
    ADDRESS = "address"
    CONTROL_TARGET = "control_target"


class EaOperand(Operand):
    """An operand encoded by a compact field of an EA profile. width is the interpretation width (and index scale)."""

    kind: Literal["ea"]
    profile: Ref[EaProfile]
    role: EaRole
    access: Access | None = None
    width: Width
    exclude: list[Ref[EaForm]] = []
    reason: ConstraintReason | None = None

    @model_validator(mode="after")
    def _access(self) -> Self:
        if (self.role is EaRole.VALUE) != (self.access is not None):
            raise ValueError(f"{self.name}: a value-role EA operand states access, and only it")
        if self.reason is not None and not self.exclude:
            raise ValueError(f"{self.name}: reason explains excluded forms")
        return self
