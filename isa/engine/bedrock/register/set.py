"""`RegisterSet` ordered register list or inclusive group slice (D5, D7)."""

from __future__ import annotations

from typing import Self

from pydantic import BaseModel, ConfigDict, model_validator

from bedrock.declaration.error import LoadError
from bedrock.declaration.reference import Ref
from bedrock.declaration.specification import Spec
from bedrock.register import Register
from bedrock.register.group import RegisterGroup


class RegisterSet(BaseModel):
    """Explicit register sequence or `{start, end}` slice within a single `RegisterGroup`."""

    model_config = ConfigDict(extra="forbid", arbitrary_types_allowed=True)

    registers: tuple[Ref[Register], ...] = ()
    start: Ref[Register] | None = None
    end: Ref[Register] | None = None

    @model_validator(mode="before")
    @classmethod
    def _coerce_sequence(cls, data: object) -> object:
        if isinstance(data, list):
            return {"registers": data}
        return data

    @model_validator(mode="after")
    def _validate_exclusive_form(self) -> Self:
        has_list = len(self.registers) > 0
        has_start = self.start is not None
        has_end = self.end is not None
        if has_start != has_end:
            raise ValueError("register range requires both start and end")
        if has_list == has_start:
            raise ValueError("register set must specify either registers or {start, end}")
        return self

    def expand(self, spec: Spec) -> tuple[Register, ...]:
        """Resolve this set into an ordered tuple of concrete `Register` entities."""
        if self.registers:
            return tuple(ref.target for ref in self.registers)
        assert self.start is not None and self.end is not None
        start_reg = self.start.target
        end_reg = self.end.target
        group_path = start_reg.path.parent
        if group_path is None:
            raise LoadError(f"register {start_reg.path} has no enclosing group")
        group = spec.require(group_path, RegisterGroup)
        members = list(group.members)
        if end_reg not in members:
            raise LoadError(f"{self.end.path} is not a member of {group.path}")
        start_idx = members.index(start_reg)
        end_idx = members.index(end_reg)
        if end_idx < start_idx:
            raise LoadError(f"{self.end.path} precedes {self.start.path} in {group.path}")
        return tuple(members[start_idx : end_idx + 1])
