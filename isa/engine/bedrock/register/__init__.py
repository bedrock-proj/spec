"""Registers: architectural state with a name, a reset value and, by its group, a width."""

from __future__ import annotations

from enum import StrEnum

from pydantic import Field

from bedrock.cpuid.field import CpuidField
from bedrock.format.formatted import FormattedLayoutMixin
from bedrock.ref import Ref
from bedrock.reset import ResetState
from bedrock.value_table.owner import ValueTableOwnerMixin


class RegisterRole(StrEnum):
    """What the loader looks a register up by. flags: the register whose fields instructions' flags effects name."""

    FLAGS = "flags"


class Register(ResetState, FormattedLayoutMixin, ValueTableOwnerMixin):
    """encoding is present only in an encoded group. Its layout, own or by format, is as long as the group width.

    availability names the CPUID predicate that reports whether the register is implemented (a performance counter);
    a register without one exists wherever its unit is available.
    """

    description: str
    encoding: int | None = Field(default=None, ge=0)
    role: RegisterRole | None = None
    availability: Ref[CpuidField] | None = None

    @property
    def number(self) -> int | None:
        return self.encoding
