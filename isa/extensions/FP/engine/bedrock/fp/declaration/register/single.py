"""One register of the FP module, as opposed to numbered registers."""

from typing import Literal

from bedrock.isa.declaration.register.role import RegisterRole
from bedrock.isa.declaration.register.single import GenericSingleRegisterDeclaration


class SingleRegisterDeclaration(GenericSingleRegisterDeclaration[RegisterRole | Literal["fflags"]]):
    """A single register of the FP module. `role: fflags` marks the register whose fields `fflags` names."""
