"""One register of a register group, as opposed to numbered registers."""

from typing import Generic, Literal, TypeVar

from bedrock.declaration.latex_string import LatexString
from bedrock.declaration.layout.main import BitLayoutDeclaration
from bedrock.declaration.main import Declaration
from bedrock.declaration.reference import SpecificationReferenceDeclaration
from bedrock.isa.declaration.register.reset import RegisterResetDeclaration

# The roles the base module gives a register. A module that adds a role closes the frame with a wider union.
type RegisterRole = Literal[
    "code_segment", "data_segment", "flags", "program_counter", "stack_pointer", "stack_segment"
]

RoleT = TypeVar("RoleT", covariant=True)


# An open frame must be covariant so that code taking the base register takes every module's register. PEP 695 type
# parameters infer variance, and mypy infers pydantic fields as invariant, so the frame declares its TypeVar.
class GenericSingleRegisterDeclaration(Declaration, Generic[RoleT]):  # noqa: UP046
    """A single register whose role words a module chooses. `encoding` is its number in a register operand field."""

    description: LatexString
    layout: BitLayoutDeclaration | SpecificationReferenceDeclaration | None = None
    reset: int | SpecificationReferenceDeclaration | RegisterResetDeclaration[int] | None = None
    role: RoleT | None = None
    encoding: int | None = None
    availability: SpecificationReferenceDeclaration | None = None


class SingleRegisterDeclaration(GenericSingleRegisterDeclaration[RegisterRole]):
    """A single register of the base module."""
