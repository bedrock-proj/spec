"""Register roles: what the engine looks a register up by. A unit's engine code contributes the roles that it knows, and
a register declaration takes one by its name.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Annotated, Any

from pydantic import PlainValidator, ValidationInfo

from bedrock.errors import LoadError
from bedrock.loader.context import validation


@dataclass(frozen=True)
class RegisterRole:
    name: str


# The register whose fields the flags effects of instructions name.
FLAGS = RegisterRole("flags")
# The register that addresses byte 0 of the current instruction.
PROGRAM_COUNTER = RegisterRole("program_counter")


def _role(value: Any, info: ValidationInfo) -> RegisterRole:
    if isinstance(value, RegisterRole):
        return value
    context = validation(info)
    if context is None:
        raise ValueError("a register role is looked up only while loading")
    try:
        role: RegisterRole = context.load.member(RegisterRole, value, context.origin, "register role")
    except LoadError as error:
        # A validator reports through ValueError, so the load names the file and the field.
        raise ValueError(str(error)) from None
    return role


# A role that the declaring unit sees, by its name.
RoleField = Annotated[RegisterRole, PlainValidator(_role)]
