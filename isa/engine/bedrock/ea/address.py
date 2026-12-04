"""The address of a memory form: segment, base, index and displacement slots, each present or absent."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field

from bedrock.loader.registry import Registry
from bedrock.local_name import LocalName
from bedrock.ref import Ref
from bedrock.register import Register, role_register
from bedrock.register.group_selector import GroupSelectorMixin
from bedrock.register.role import DATA_SEGMENT, PROGRAM_COUNTER

# The width of an address: an effective address, the sum a displacement or a relative target joins, a linear address.
ADDRESS_BITS = 64


class Update(StrEnum):
    """Autoupdate of a base or index register. The amount follows from the operand's interpretation width."""

    POST_INC = "post_inc"
    PRE_DEC = "pre_dec"


class FieldRegister(BaseModel):
    """A register the form's field selects; field is the letter of a register field of the form."""

    model_config = ConfigDict(extra="forbid", arbitrary_types_allowed=True)

    field: LocalName[GroupSelectorMixin]
    update: Update | None = None


class FixedRegister(BaseModel):
    """A register the form names by path (SP, PC)."""

    model_config = ConfigDict(extra="forbid", populate_by_name=True)

    target: Ref[Register] = Field(alias="register")
    update: Update | None = None


@dataclass(frozen=True)
class SegmentField:
    """The segment register is the one that a register field of the form selects."""

    field: LocalName[GroupSelectorMixin]


@dataclass(frozen=True)
class SegmentRegister:
    """The segment register is this register."""

    register: Register


type SegmentChoice = SegmentField | SegmentRegister


class Address(BaseModel):
    """No base is a zero base. segment is the letter of the form's segment field, if it has one."""

    model_config = ConfigDict(extra="forbid", arbitrary_types_allowed=True, populate_by_name=True)

    segment_field: LocalName[GroupSelectorMixin] | None = Field(default=None, alias="segment")
    base: FieldRegister | FixedRegister | None = None
    index: FieldRegister | None = None

    def notation(self, displacement: str | None) -> str:
        """The assembler notation (manual 6): [SREG(s):base + index * scale + displacement], a missing base as 0."""
        terms = [_register(self.base) if self.base is not None else "0"]
        if self.index is not None:
            terms.append(f"{_register(self.index)} * scale")
        if displacement is not None:
            terms.append(displacement)
        segment = f"{_selector(self.segment_field)}:" if self.segment_field is not None else ""
        return f"[{segment}{' + '.join(terms)}]"

    def segment(self, registry: Registry) -> SegmentChoice:
        """The segment register the form uses (Effective Address chapter): the one its segment field selects, else
        the segment of a fixed base register that has one, else the register whose role is data_segment. Needs
        resolved references.
        """
        if self.segment_field is not None:
            return SegmentField(self.segment_field)
        if isinstance(self.base, FixedRegister) and (segment := self.base.target.get().segment) is not None:
            return SegmentRegister(segment.get())
        return SegmentRegister(role_register(registry, DATA_SEGMENT))

    def relative(self) -> bool:
        """The base is the program counter, so the address is the instruction's own address plus the rest. Needs
        resolved references.
        """
        return isinstance(self.base, FixedRegister) and self.base.target.get().role is PROGRAM_COUNTER

    def fields(self) -> list[LocalName[GroupSelectorMixin]]:
        """The register fields the address names: segment, base, index."""
        found = [self.segment_field]
        found += [register.field for register in (self.base, self.index) if isinstance(register, FieldRegister)]
        return [name for name in found if name is not None]

    def bind_fields(self, fields: Mapping[str, GroupSelectorMixin]) -> None:
        """Resolves the letters the address names among the register fields of the form, by letter."""
        missing = sorted(name.name for name in self.fields() if name.name not in fields)
        if missing:
            raise ValueError(f"address names fields {missing} the form does not have as register fields")
        for name in self.fields():
            name.bind(fields[name.name])


def _selector(field: LocalName[GroupSelectorMixin]) -> str:
    return f"{field.get().group.get().notation}({field.name})"


def _register(register: FieldRegister | FixedRegister) -> str:
    name = _selector(register.field) if isinstance(register, FieldRegister) else register.target.get().name
    if register.update is Update.POST_INC:
        return f"{name}++"
    if register.update is Update.PRE_DEC:
        return f"--{name}"
    return name
