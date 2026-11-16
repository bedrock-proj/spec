from __future__ import annotations

from enum import StrEnum
from typing import ClassVar, Literal, Self

from pydantic import model_validator

from bedrock.constraint_reason import ConstraintReason
from bedrock.ea.form import EaForm
from bedrock.ea.profile import EaProfile
from bedrock.errors import LoadError
from bedrock.instruction.operand import Operand
from bedrock.instruction.operand.access import Access
from bedrock.instruction.operand.group import GroupOperand
from bedrock.instruction.operand.mixin.width import Width, WidthMixin
from bedrock.instruction.operand.place import Place
from bedrock.ref import Ref


class EaRole(StrEnum):
    """value reads or writes the operand; address uses the calculated address; control_target is a jump target."""

    VALUE = "value"
    ADDRESS = "address"
    CONTROL_TARGET = "control_target"


class EaOperand(WidthMixin, Operand):
    """An operand encoded by the compact field of an EA profile. width is the interpretation width (and index scale).

    A memory value as wide as a register operand of the form (a register pair in LDP, a predicate image in PMOV)
    names that operand as its width.
    """

    places: ClassVar = frozenset({Place.FIELD})
    width_targets: ClassVar[str] = "a size or register operand"

    kind: Literal["ea"]
    profile: Ref[EaProfile]
    role: EaRole
    access: Access
    width: Width
    exclude: list[Ref[EaForm]] = []
    reason: Ref[ConstraintReason] | None = None

    @model_validator(mode="after")
    def _reason(self) -> Self:
        if self.reason is not None and not self.exclude:
            raise ValueError(f"{self.name}: reason explains excluded forms")
        return self

    def accepts_width(self, target: Operand | None) -> bool:
        return super().accepts_width(target) or isinstance(target, GroupOperand)

    def field_values(self, letter: str, width: int, where: str) -> frozenset[int] | None:
        profile = self.profile.get()
        if width != profile.compact_bits:
            raise LoadError(
                f"{where}: field {letter} ({self.name}) is {width} bits; "
                f"{profile.path} fields are {profile.compact_bits}"
            )
        for excluded in self.exclude:
            if excluded.get() not in profile.forms:
                raise LoadError(f"{where}: {self.name} excludes {excluded.path}, which is not in {profile.path}")
        return None
