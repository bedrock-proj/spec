"""A payload that selects a control register."""

from typing import Literal

from bedrock.isa.declaration.instruction.form.payload.main import InstructionFormPayloadOperandDeclaration


class InstructionFormControlRegisterPayloadOperandDeclaration(InstructionFormPayloadOperandDeclaration):
    """A control register."""

    kind: Literal["control_register"]
