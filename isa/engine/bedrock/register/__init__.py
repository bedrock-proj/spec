"""Registers: architectural state with a name, a reset value and, by its group, a width."""

from __future__ import annotations

from pydantic import Field

from bedrock.cpuid.field import CpuidField
from bedrock.errors import LoadError
from bedrock.format.formatted import FormattedLayoutMixin
from bedrock.loader.registry import Registry
from bedrock.ref import Ref
from bedrock.register.role import RegisterRole, RoleField
from bedrock.reset import ArchitecturalState
from bedrock.value_table.owner import ValueTableOwnerMixin


class Register(ArchitecturalState, FormattedLayoutMixin, ValueTableOwnerMixin):
    """encoding is present only in an encoded group. Its layout, own or by format, is as long as the group width.

    availability names the CPUID predicate that reports whether the register is implemented (a performance counter);
    a register without one exists wherever its unit is available. segment is the segment register that a memory form
    whose base is this register uses (SS for SP).
    """

    description: str
    encoding: int | None = Field(default=None, ge=0)
    role: RoleField | None = None
    availability: Ref[CpuidField] | None = None
    segment: Ref[Register] | None = None

    @property
    def number(self) -> int | None:
        return self.encoding


def role_register(registry: Registry, role: RegisterRole) -> Register:
    """The one register whose role is role."""
    found = [register for register in registry.all(Register) if register.role is role]
    if len(found) != 1:
        raise LoadError(f"one register has role {role.name}, not {[register.path for register in found]}")
    return found[0]
