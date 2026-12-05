"""Implicit architectural or control register access."""

from __future__ import annotations

from typing import Literal

from pydantic import ConfigDict, Field

from bedrock.control_register import ControlRegister
from bedrock.declaration.reference import Ref
from bedrock.instruction.implicit import ImplicitAccess
from bedrock.register import Register


class ImplicitRegister(ImplicitAccess):
    """Implicit dependency on an architectural `Register` or `ControlRegister`."""

    model_config = ConfigDict(extra="forbid", arbitrary_types_allowed=True, populate_by_name=True)

    kind: Literal["register"] = "register"
    target: Ref[Register | ControlRegister] = Field(alias="register")
