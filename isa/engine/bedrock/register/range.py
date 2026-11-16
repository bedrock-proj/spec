from __future__ import annotations

from pydantic import BaseModel, ConfigDict

from bedrock.errors import LoadError
from bedrock.loader.registry import Registry
from bedrock.ref import Ref
from bedrock.register import Register
from bedrock.register.group import RegisterGroup


class RegisterRange(BaseModel):
    """Registers start..end of one group, in the group's order (U-051)."""

    model_config = ConfigDict(extra="forbid")

    start: Ref[Register]
    end: Ref[Register]

    def expand(self, registry: Registry) -> list[Register]:
        """Needs resolved references."""
        start, end = self.start.get(), self.end.get()
        group = group_of(registry, start)
        members = list(group.members)
        if end not in members or members.index(end) < members.index(start):
            raise LoadError(f"{self.end.path} does not follow {self.start.path} in {group.path}")
        return members[members.index(start) : members.index(end) + 1]


def group_of(registry: Registry, register: Register) -> RegisterGroup:
    """The group a register is a member of, its own or the one another unit added it to."""
    return next(group for group in registry if isinstance(group, RegisterGroup) and register in group.members)
