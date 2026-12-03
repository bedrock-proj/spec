from __future__ import annotations

from collections.abc import Sequence
from enum import StrEnum
from functools import lru_cache
from typing import ClassVar, Literal

from bedrock.ea.form import EaForm
from bedrock.ea.form.compact import CompactForm
from bedrock.ea.form.compact.escape import EscapeForm
from bedrock.ea.form.extended import ExtendedForm
from bedrock.ea.profile import EaProfile
from bedrock.errors import LoadError
from bedrock.instruction.operand import Operand
from bedrock.instruction.operand.group import GroupOperand
from bedrock.instruction.operand.mixin.addressing import AddressingMixin
from bedrock.instruction.operand.mixin.width import Width, WidthMixin
from bedrock.instruction.operand.place import Place
from bedrock.ref import Ref
from bedrock.statement.spelled import EaWriting, Same, Spelled, Writing
from bedrock.statement.value import Integers


class EaRole(StrEnum):
    """value reads or writes the operand; address uses the calculated address; control_target is a jump target."""

    VALUE = "value"
    ADDRESS = "address"
    CONTROL_TARGET = "control_target"


class EaOperand(AddressingMixin, WidthMixin, Operand):
    """An operand encoded by the compact field of an EA profile. width is the interpretation width (and index scale).

    A memory value as wide as a register operand of the form (a register pair in LDP, a predicate value in PMOV)
    names that operand as its width.
    """

    places: ClassVar = frozenset({Place.FIELD})
    width_targets: ClassVar[str] = "a size or register operand"

    kind: Literal["ea"]
    profile: Ref[EaProfile]
    role: EaRole
    width: Width
    exclude: list[Ref[EaForm]] = []

    def accepts_width(self, target: Operand | None) -> bool:
        return super().accepts_width(target) or isinstance(target, GroupOperand)

    def field_values(self, letter: str, width: int, where: str) -> frozenset[int] | None:
        """Every compact value but those of the excluded compact forms. An excluded value decodes as a value the
        operand does not allow, like any other operand's (U-167); an excluded descriptor form is checked after the
        descriptor is read.
        """
        removed: set[int] = set()
        for excluded in self.exclude:
            form = excluded.get()
            if isinstance(form, CompactForm):
                removed.update(value for found in form.encodings() for value in found.pattern.values_in(width - 1, 0))
        return frozenset(range(1 << width)) - removed if removed else None

    def check_field(self, letter: str, width: int, where: str) -> None:
        """The field is as wide as the profile's compact field, and each excluded form is a form of the profile."""
        profile = self.profile.get()
        if width != profile.compact_bits:
            raise LoadError(
                f"{where}: field {letter} ({self.name}) is {width} bits; "
                f"{profile.path} fields are {profile.compact_bits}"
            )
        for excluded in self.exclude:
            if excluded.get() not in profile.all_forms:
                raise LoadError(f"{where}: {self.name} excludes {excluded.path}, which is not in {profile.path}")

    def spelled(self, writing: Writing) -> Sequence[Spelled]:
        """Each EA form of the profile that the operand does not exclude, with each payload width it has. An EXT escape
        writes nothing of its own: an extended form whose descriptor length the escape gives follows it.
        """
        width = self.value_bits(writing.size, writing.where)
        scale = Integers.point(width // 8) if isinstance(width, int) else Integers.known()
        excluded = frozenset(form.get().path for form in self.exclude)
        try:
            return _ways(Same(self.profile.get()), excluded, EaWriting(self.name, width, scale))
        except LoadError as error:
            raise LoadError(f"{writing.where}: {error}") from None

    def notation(self, bits: int | None) -> str:
        return "<ea>"

    def summary(self) -> str:
        profile = self.profile.get().name
        if self.role is EaRole.ADDRESS:
            return f"<ea> ({profile}), its address"
        if self.role is EaRole.CONTROL_TARGET:
            return f"<ea> ({profile}), the control-transfer target"
        return f"<ea> ({profile}), its value"


@lru_cache(maxsize=256)
def _ways(profile: Same, excluded: frozenset[str], writing: EaWriting) -> tuple[Spelled, ...]:
    found = profile.item
    assert isinstance(found, EaProfile)
    forms = [form for form in found.all_forms if form.path not in excluded]
    ways: list[Spelled] = []
    for form in forms:
        if isinstance(form, EscapeForm):
            for encoding in form.encodings():
                length = encoding.variant.descriptor_bytes
                for extended in forms:
                    if isinstance(extended, ExtendedForm) and extended.descriptor_length() == length:
                        ways += extended.spelled_after(writing, encoding.pattern, encoding.payload)
        elif not isinstance(form, ExtendedForm):
            ways += form.spelled(writing)
    return tuple(ways)
