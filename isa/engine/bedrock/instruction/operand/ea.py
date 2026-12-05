"""Effective-address (`EA`) instruction operand and role classification."""

from __future__ import annotations

from enum import StrEnum
from typing import Literal

from bedrock.declaration.error import LoadError
from bedrock.declaration.reference import Ref
from bedrock.ea.form import Form as EaForm
from bedrock.ea.profile import Profile
from bedrock.instruction.operand import Operand, Width, WidthMixin


class EaRole(StrEnum):
    """How an instruction uses an effective-address operand (U-087)."""

    VALUE = "value"
    ADDRESS = "address"
    CONTROL_TARGET = "control_target"


class EaOperand(Operand, WidthMixin):
    """Instruction operand selecting an addressing form under an EA `Profile`."""

    kind: Literal["ea"] = "ea"
    profile: Ref[Profile]
    role: EaRole
    width: Width
    exclude: tuple[Ref[EaForm], ...] = ()

    def check_encoding_width(self, encoding_bits: int, where: str) -> None:
        profile = self.profile.target
        if encoding_bits != profile.compact_bits:
            raise LoadError(
                f"{where}: EA field is {encoding_bits} bits, profile {profile.path} requires {profile.compact_bits}"
            )
        allowed = {form.path for form in profile.all_forms}
        for excluded in self.exclude:
            if excluded.path not in allowed:
                raise LoadError(f"{where}: excluded EA form {excluded.path} does not belong to {profile.path}")
