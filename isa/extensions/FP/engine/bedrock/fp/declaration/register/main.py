"""A register of FP: the base roles and `fflags`."""

from typing import Literal

from bedrock.isa.declaration.register.main import GenericRegisterDeclaration
from bedrock.isa.declaration.register.role import RegisterRole


class RegisterDeclaration(GenericRegisterDeclaration[RegisterRole | Literal["fflags"]]):
    """A register of FP. `role: fflags` marks the register whose fields `fflags` names (D10)."""
