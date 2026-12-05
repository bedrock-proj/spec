"""Effective-address `Address` and `Role`-based default segment selection (D5, D6, Q4)."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field

from bedrock.declaration.reference import LocalName, Ref
from bedrock.declaration.specification import Spec
from bedrock.register import Register, find_by_role
from bedrock.register.group import RegisterGroup
from bedrock.role import Role


class RegisterField(BaseModel):
    """EA encoding bit field selecting a register from a `RegisterGroup`."""

    model_config = ConfigDict(extra="forbid", arbitrary_types_allowed=True)

    name: str
    group: Ref[RegisterGroup]

    def check_width(self, letter: str, width: int, where: str) -> None:
        self.group.target.check_selector_width(width, where=f"{where}: field {letter} ({self.name})")


class Update(StrEnum):
    """Base/index autoupdate direction on an addressing form."""

    POST_INC = "post_inc"
    PRE_DEC = "pre_dec"


class FieldRegister(BaseModel):
    """Register selected by an encoding field letter of the enclosing `Form`."""

    model_config = ConfigDict(extra="forbid", arbitrary_types_allowed=True)

    field: LocalName[RegisterField]
    update: Update | None = None


class FixedRegister(BaseModel):
    """Register named directly by path (`PC` or `SP`)."""

    model_config = ConfigDict(extra="forbid", arbitrary_types_allowed=True, populate_by_name=True)

    target: Ref[Register] = Field(alias="register")
    update: Update | None = None


@dataclass(frozen=True)
class SegmentField:
    """Segment register selected dynamically by a `Form` encoding field."""

    field: LocalName[RegisterField]


@dataclass(frozen=True)
class SegmentRegister:
    """Segment register fixed by architectural default-segment rules (Q4)."""

    register: Register


type SegmentChoice = SegmentField | SegmentRegister


class Address(BaseModel):
    """Structured memory address components (segment, base, index) and notation."""

    model_config = ConfigDict(extra="forbid", arbitrary_types_allowed=True, populate_by_name=True)

    segment_field: LocalName[RegisterField] | None = Field(default=None, alias="segment")
    base: FieldRegister | FixedRegister | None = None
    index: FieldRegister | None = None

    def fields(self) -> tuple[LocalName[RegisterField], ...]:
        """Return all `LocalName[RegisterField]` references declared by this address."""
        found: list[LocalName[RegisterField]] = []
        if self.segment_field is not None:
            found.append(self.segment_field)
        if isinstance(self.base, FieldRegister):
            found.append(self.base.field)
        if self.index is not None:
            found.append(self.index.field)
        return tuple(found)

    def bind_fields(self, fields: Mapping[str, RegisterField]) -> None:
        """Bind segment/base/index letters to the form's declared register fields."""
        names = self.fields()
        missing = sorted(local.name for local in names if local.name not in fields)
        if missing:
            raise ValueError(f"address names undeclared register fields: {missing}")
        for local in names:
            local.bind(fields[local.name])

    def default_segment(self, spec: Spec) -> SegmentChoice:
        """Resolve the segment choice per U-080 / Q4 (`PC -> CS`, `SP -> SS`, else `DS`)."""
        if self.segment_field is not None:
            return SegmentField(self.segment_field)
        if isinstance(self.base, FixedRegister):
            role = self.base.target.target.role
            if role is Role.PROGRAM_COUNTER:
                return SegmentRegister(find_by_role(spec, Role.CODE_SEGMENT))
            if role is Role.STACK_POINTER:
                return SegmentRegister(find_by_role(spec, Role.STACK_SEGMENT))
        return SegmentRegister(find_by_role(spec, Role.DATA_SEGMENT))

    @staticmethod
    def register_label(reg: FieldRegister | FixedRegister) -> str:
        """Architectural selector or register label (without `++`/`--` suffix) for EA flow diagrams."""
        return _format_selector(reg.field) if isinstance(reg, FieldRegister) else reg.target.target.identity

    @staticmethod
    def selector_label(field: LocalName[RegisterField]) -> str:
        """Architectural selector label such as `SREG(s)`."""
        return _format_selector(field)

    def has_update(self) -> bool:
        """Return True when either `base` or `index` performs an autoupdate."""
        return any(reg is not None and reg.update is not None for reg in (self.base, self.index))

    def updated_parts(self) -> tuple[tuple[str, Update, bool], ...]:
        """Return `(register_label, Update, is_base)` entries for updated base/index registers."""
        found: list[tuple[str, Update, bool]] = []
        if self.base is not None and self.base.update is not None:
            found.append((self.register_label(self.base), self.base.update, True))
        if self.index is not None and self.index.update is not None:
            found.append((self.register_label(self.index), self.index.update, False))
        return tuple(found)

    def relative(self) -> bool:
        """Return True when addressing is PC-relative (`base` has `Role.PROGRAM_COUNTER`)."""
        return isinstance(self.base, FixedRegister) and self.base.target.target.role is Role.PROGRAM_COUNTER

    def notation(self, displacement: str | None) -> str:
        """Format `[SREG(s):base + index * scale + displacement]` assembler notation."""
        terms = [_format_register(self.base) if self.base is not None else "0"]
        if self.index is not None:
            terms.append(f"{_format_register(self.index)} * scale")
        if displacement is not None:
            terms.append(displacement)
        prefix = f"{_format_selector(self.segment_field)}:" if self.segment_field is not None else ""
        return f"[{prefix}{' + '.join(terms)}]"


def _format_selector(field: LocalName[RegisterField]) -> str:
    notation = field.target.group.target.notation or field.target.group.target.identity
    return f"{notation}({field.name})"


def _format_register(reg: FieldRegister | FixedRegister) -> str:
    label = _format_selector(reg.field) if isinstance(reg, FieldRegister) else reg.target.target.identity
    if reg.update is Update.POST_INC:
        return f"{label}++"
    if reg.update is Update.PRE_DEC:
        return f"--{label}"
    return label
