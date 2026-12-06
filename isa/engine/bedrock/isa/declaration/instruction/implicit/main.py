"""An operand the instruction uses without its syntax naming it."""

from typing import Annotated

from pydantic import Field

from bedrock.isa.declaration.instruction.implicit.memory import InstructionImplicitMemoryDeclaration
from bedrock.isa.declaration.instruction.implicit.register import InstructionImplicitRegisterDeclaration
from bedrock.isa.declaration.instruction.implicit.stack import InstructionImplicitStackDeclaration

type InstructionImplicitDeclaration = Annotated[
    InstructionImplicitRegisterDeclaration | InstructionImplicitStackDeclaration | InstructionImplicitMemoryDeclaration,
    Field(discriminator="kind"),
]
