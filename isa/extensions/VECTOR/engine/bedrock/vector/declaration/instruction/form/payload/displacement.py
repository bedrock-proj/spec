"""A payload that holds an address displacement."""

from typing import Literal

from bedrock.isa.declaration.instruction.form.payload.main import InstructionFormPayloadOperandDeclaration


class InstructionFormDisplacementPayloadOperandDeclaration(InstructionFormPayloadOperandDeclaration):
    """A displacement, `signed` or not."""

    kind: Literal["displacement"]
    signed: bool
