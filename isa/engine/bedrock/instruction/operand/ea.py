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

    A memory value as wide as a register operand of the form (a register pair in LDP, a predicate value in PMOV)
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
        """Every compact value but those of the excluded compact forms. An excluded value decodes as a value the
        operand does not allow, like any other operand's (U-167); an excluded descriptor form is checked after the
        descriptor is read.
        """
        profile = self.profile.get()
        if width != profile.compact_bits:
            raise LoadError(
                f"{where}: field {letter} ({self.name}) is {width} bits; "
                f"{profile.path} fields are {profile.compact_bits}"
            )
        removed: set[int] = set()
        for excluded in self.exclude:
            form = excluded.get()
            if form not in profile.all_forms:
                raise LoadError(f"{where}: {self.name} excludes {excluded.path}, which is not in {profile.path}")
            if form.descriptor_length() is None:
                removed.update(value for pattern in form.bit_patterns() for value in pattern.values_in(width - 1, 0))
        return frozenset(range(1 << width)) - removed if removed else None

    def notation(self, bits: int | None) -> str:
        return "<ea>"

    def summary(self) -> str:
        profile = self.profile.get().name
        if self.role is EaRole.ADDRESS:
            return f"<ea> ({profile}), its address"
        if self.role is EaRole.CONTROL_TARGET:
            return f"<ea> ({profile}), the control-transfer target"
        return f"<ea> ({profile}), {self.access.words}"
