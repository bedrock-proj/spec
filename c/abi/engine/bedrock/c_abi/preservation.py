"""The C call preservation sets (U-154): for each row of architectural state, the registers a callee preserves. The
other registers of the row are volatile.
"""

from __future__ import annotations

from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field

from bedrock.entity import Entity
from bedrock.errors import LoadError
from bedrock.loader.context import LoadContext
from bedrock.loader.kind import DeclarationKind
from bedrock.loader.registry import Registry
from bedrock.ref import Ref
from bedrock.register import Register
from bedrock.register.group import RegisterGroup
from bedrock.register.range import RegisterRange

type Registers = list[Ref[Register] | RegisterRange]


def expand(registers: Ref[RegisterGroup] | Registers, registry: Registry) -> list[Register]:
    """The registers, a group or each range in its group's order. Needs resolved references."""
    if isinstance(registers, Ref):
        return list(registers.get().members)
    return [
        register
        for item in registers
        for register in (item.expand(registry) if isinstance(item, RegisterRange) else [item.get()])
    ]


class PreservationRow(BaseModel):
    """One kind of state: its registers, a whole group or a list, and the ones a callee preserves."""

    model_config = ConfigDict(extra="forbid")

    state: str = Field(min_length=1)
    registers: Ref[RegisterGroup] | Annotated[Registers, Field(min_length=1)]
    preserved: Registers = []

    def members(self, registry: Registry) -> list[Register]:
        return expand(self.registers, registry)

    def kept(self, registry: Registry) -> list[Register]:
        return expand(self.preserved, registry)

    def volatile(self, registry: Registry) -> list[Register]:
        kept = self.kept(registry)
        return [register for register in self.members(registry) if register not in kept]


class Preservation(Entity):
    """The rows in the order of the document's table."""

    description: str
    rows: list[PreservationRow] = Field(min_length=1)


class PreservationKind(DeclarationKind[object, Preservation]):
    def check(self, context: LoadContext, owner: object, preservation: Preservation) -> None:
        registry = context.registry
        seen: set[str] = set()
        for row in preservation.rows:
            members = row.members(registry)
            for register in members:
                if register.path in seen:
                    raise LoadError(f"{preservation.path}: {register.path} is in two rows")
                seen.add(register.path)
            for register in row.kept(registry):
                if register not in members:
                    raise LoadError(f"{preservation.path}: {register.path} is preserved but not in row {row.state!r}")


PRESERVATION = PreservationKind("preservation", "preservation.yaml", Preservation)
