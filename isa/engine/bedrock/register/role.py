"""Register roles: what the engine looks a register up by. A unit's engine code contributes the roles that it knows, and
a register declaration takes one by its name.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Annotated

from bedrock.loader.context import FamilyMember


@dataclass(frozen=True)
class RegisterRole:
    name: str


# The register whose fields the flags effects of instructions name.
FLAGS = RegisterRole("flags")
# The register that addresses byte 0 of the current instruction.
PROGRAM_COUNTER = RegisterRole("program_counter")

# A role that the declaring unit sees, by its name.
RoleField = Annotated[RegisterRole, FamilyMember(RegisterRole, "register role")]
