"""The address of a memory form: segment, base, index and displacement slots, each present or absent."""

from __future__ import annotations

from collections.abc import Mapping
from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field

from bedrock.ref import Ref
from bedrock.register import Register
from bedrock.register.group_selector import GroupSelectorMixin
from bedrock.register.role import PROGRAM_COUNTER

# The width of an address: an effective address, the sum a displacement or a relative target joins, a linear address.
ADDRESS_BITS = 64


class Update(StrEnum):
    """Autoupdate of a base or index register. The amount follows from the operand's interpretation width."""

    POST_INC = "post_inc"
    PRE_DEC = "pre_dec"


class FieldRegister(BaseModel):
    """A register the form's field selects."""

    model_config = ConfigDict(extra="forbid")

    field: str
    update: Update | None = None


class FixedRegister(BaseModel):
    """A register the form names by path (SP, PC). SP selects SS and PC selects CS by default."""

    model_config = ConfigDict(extra="forbid", populate_by_name=True)

    target: Ref[Register] = Field(alias="register")
    update: Update | None = None


class Address(BaseModel):
    """No base is a zero base. No segment means the default data segment DS, or SS for SP and CS for PC."""

    model_config = ConfigDict(extra="forbid")

    segment: str | None = None
    base: FieldRegister | FixedRegister | None = None
    index: FieldRegister | None = None

    def notation(self, fields: Mapping[str, GroupSelectorMixin], displacement: str | None) -> str:
        """The assembler notation (manual 6): [SREG(s):base + index * scale + displacement], a missing base as 0."""
        terms = [_register(self.base, fields) if self.base is not None else "0"]
        if self.index is not None:
            terms.append(f"{_register(self.index, fields)} * scale")
        if displacement is not None:
            terms.append(displacement)
        segment = f"{_selector(self.segment, fields)}:" if self.segment is not None else ""
        return f"[{segment}{' + '.join(terms)}]"

    def relative(self) -> bool:
        """The base is the program counter, so the address is the instruction's own address plus the rest. Needs
        resolved references.
        """
        return isinstance(self.base, FixedRegister) and self.base.target.get().role is PROGRAM_COUNTER

    def letters(self) -> set[str]:
        named = [self.segment, getattr(self.base, "field", None), getattr(self.index, "field", None)]
        return {letter for letter in named if letter is not None}

    def check_fields(self, registers: set[str]) -> None:
        """The address names only register fields of the form; registers holds their letters."""
        missing = self.letters() - registers
        if missing:
            raise ValueError(f"address names fields {sorted(missing)} the form does not have as register fields")


def _selector(letter: str, fields: Mapping[str, GroupSelectorMixin]) -> str:
    return f"{fields[letter].group.get().notation}({letter})"


def _register(register: FieldRegister | FixedRegister, fields: Mapping[str, GroupSelectorMixin]) -> str:
    name = _selector(register.field, fields) if isinstance(register, FieldRegister) else register.target.get().name
    if register.update is Update.POST_INC:
        return f"{name}++"
    if register.update is Update.PRE_DEC:
        return f"--{name}"
    return name
