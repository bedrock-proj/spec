"""Architectural `Register` declaration and `Role` lookup (D5, D6)."""

from __future__ import annotations

from typing import Self

from pydantic import Field as PydanticField
from pydantic import model_validator

from bedrock.cpuid.field.predicate import PredicateField
from bedrock.declaration.entity import Entity
from bedrock.declaration.error import LoadError
from bedrock.declaration.reference import Ref
from bedrock.declaration.specification import Spec
from bedrock.layout import Layout, LayoutMixin
from bedrock.layout.field import Field
from bedrock.layout.format import Format
from bedrock.reset import ResetMixin
from bedrock.role import Role


class Register(Entity, LayoutMixin[Field], ResetMixin):
    """Named architectural register belonging to a `RegisterGroup`."""

    encoding: int | None = PydanticField(default=None, ge=0)
    role: Role | None = None
    format: Ref[Format] | None = None
    availability: Ref[PredicateField] | None = None

    @model_validator(mode="after")
    def _reject_format_and_layout(self) -> Self:
        if self.format is not None and self.layout is not None:
            raise ValueError(f"register {self.name!r} cannot declare both format and layout")
        return self

    @property
    def is_architectural_name(self) -> bool:
        return True

    @property
    def number(self) -> int | None:
        return self.encoding

    @property
    def effective_layout(self) -> Layout[Field] | None:
        """Return this register's own layout or the layout of its referenced `Format`."""
        return self.format.target.layout if self.format is not None else self.layout


def find_by_role(spec: Spec, role: Role) -> Register:
    """Return the unique `Register` bound to `role`, raising `LoadError` if missing or duplicated."""
    found = [reg for reg in spec.all(Register) if reg.role is role]
    if len(found) != 1:
        paths = [str(reg.path) for reg in found]
        raise LoadError(f"expected one register with role {role.value!r}, found {paths}")
    return found[0]
