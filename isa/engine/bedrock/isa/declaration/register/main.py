"""`register.yaml`: one register, or registers numbered by a placeholder."""

from collections.abc import Mapping
from typing import Generic, TypeVar

from bedrock.declaration.directory import DirectoryDeclaration
from bedrock.declaration.latex_string import LatexString
from bedrock.declaration.layout.field.main import BitLayoutFieldDeclaration
from bedrock.declaration.layout.main import BitLayoutDeclaration
from bedrock.declaration.range import InclusiveRangeDeclaration
from bedrock.declaration.reference import SpecificationReferenceDeclaration
from bedrock.isa.declaration.register.reset import RegisterResetDeclaration
from bedrock.isa.declaration.register.role import RegisterRole

RoleT = TypeVar("RoleT", covariant=True)


# FP adds the role `fflags` by closing this frame with its words.
class GenericRegisterDeclaration(DirectoryDeclaration, Generic[RoleT]):  # noqa: UP046
    """A register whose `role` words a module chooses.

    `encoding` is its number in a register operand field. `array` numbers registers by a placeholder (`{n}` in `R{n}`):
    it gives the range of each placeholder, and the register numbered `i` has the encoding `encoding_base + i`.
    """

    FILE = "register.yaml"

    description: LatexString
    layout: BitLayoutDeclaration[BitLayoutFieldDeclaration] | None = None
    reset: int | SpecificationReferenceDeclaration | RegisterResetDeclaration[int] | None = None
    role: RoleT | None = None
    array: Mapping[str, InclusiveRangeDeclaration[int]] | None = None
    encoding: int | None = None
    encoding_base: int | None = None
    availability: SpecificationReferenceDeclaration | None = None


class RegisterDeclaration(GenericRegisterDeclaration[RegisterRole]):
    """A register of a module that adds no register roles (the base module, CFI, VECTOR)."""
