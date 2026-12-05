"""FP `FflagsMixin` adding `fflags:` effect contracts to floating-point instructions (D4, D5)."""

from __future__ import annotations

from pydantic import BaseModel

from bedrock.declaration.specification import Spec
from bedrock.instruction import Instruction
from bedrock.instruction.flags import FlagsEffect
from bedrock.register import find_by_role
from bedrock.role import Role


class FflagsMixin(BaseModel):
    """Schema extension adding optional `fflags` exception-flag read/write contracts."""

    fflags: FlagsEffect | None = None


def check_fflags(spec: Spec) -> None:
    """Validate every instruction declaring `fflags` against the architectural `Role.FFLAGS` register."""
    fflags_reg = find_by_role(spec, Role.FFLAGS)
    for entity in spec.entities.values():
        if isinstance(entity, Instruction) and isinstance(entity, FflagsMixin) and entity.fflags is not None:
            entity.fflags.check_against_register(fflags_reg, entity.operands, f"{entity.path}.fflags")
