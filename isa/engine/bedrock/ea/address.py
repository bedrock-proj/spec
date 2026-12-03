"""The address of a memory form: segment, base, index and displacement slots, each present or absent."""

from __future__ import annotations

from collections.abc import Mapping
from enum import StrEnum
from typing import TYPE_CHECKING

from pydantic import BaseModel, ConfigDict, Field

from bedrock.ref import Ref
from bedrock.register import Register
from bedrock.statement.line import Hole, Part, ToEa, Token
from bedrock.statement.spelled import address, fixed_register_hole, register_hole
from bedrock.statement.value import Integers

if TYPE_CHECKING:
    from bedrock.ea.form.field import EaRegisterField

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

    def notation(self, fields: Mapping[str, EaRegisterField], displacement: str | None) -> str:
        """The assembler notation (manual 6): [SREG(s):base + index * scale + displacement], a missing base as 0."""
        terms = [_register(self.base, fields) if self.base is not None else "0"]
        if self.index is not None:
            terms.append(f"{_register(self.index, fields)} * scale")
        if displacement is not None:
            terms.append(displacement)
        segment = f"{_selector(self.segment, fields)}:" if self.segment is not None else ""
        return f"[{segment}{' + '.join(terms)}]"

    def spelled(
        self,
        fields: Mapping[str, EaRegisterField],
        displacement: Integers | None,
        scale: Integers,
        owner: str,
    ) -> list[tuple[Part, ...]]:
        """The parts of each way a line writes the address of the EA operand owner, as notation() writes it with
        names and values in place of the register fields, the scale and the displacement.
        """
        segment = None if self.segment is None else _hole(self.segment, fields, owner)
        base = None if self.base is None else _parts(self.base, fields, owner)
        index = None if self.index is None else _parts(self.index, fields, owner)
        return address(segment, base, index, scale if index is not None else None, displacement, owner)

    def letters(self) -> set[str]:
        named = [self.segment, getattr(self.base, "field", None), getattr(self.index, "field", None)]
        return {letter for letter in named if letter is not None}

    def check_fields(self, registers: set[str]) -> None:
        """The address names only register fields of the form; registers holds their letters."""
        missing = self.letters() - registers
        if missing:
            raise ValueError(f"address names fields {sorted(missing)} the form does not have as register fields")


def _selector(letter: str, fields: Mapping[str, EaRegisterField]) -> str:
    return f"{fields[letter].group.get().notation}({letter})"


def _register(register: FieldRegister | FixedRegister, fields: Mapping[str, EaRegisterField]) -> str:
    name = _selector(register.field, fields) if isinstance(register, FieldRegister) else register.target.get().name
    if register.update is Update.POST_INC:
        return f"{name}++"
    if register.update is Update.PRE_DEC:
        return f"--{name}"
    return name


def _hole(letter: str, fields: Mapping[str, EaRegisterField], owner: str) -> Hole:
    field = fields[letter]
    return register_hole(field.group.get(), None, (owner,), field.per_value, ToEa(owner, letter))


def _parts(
    register: FieldRegister | FixedRegister, fields: Mapping[str, EaRegisterField], owner: str
) -> tuple[Part, ...]:
    if isinstance(register, FieldRegister):
        hole = _hole(register.field, fields, owner)
    else:
        target = register.target.get()
        hole = fixed_register_hole(target.name, (owner,))
    if register.update is Update.POST_INC:
        return (hole, Token("++"))
    if register.update is Update.PRE_DEC:
        return (Token("--"), hole)
    return (hole,)
