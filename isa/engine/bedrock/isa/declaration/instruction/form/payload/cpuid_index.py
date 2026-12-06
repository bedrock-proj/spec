"""A payload that selects a CPUID index."""

from typing import Literal

from bedrock.declaration.reference import SpecificationReferenceDeclaration
from bedrock.isa.declaration.instruction.form.payload.main import InstructionFormPayloadOperandDeclaration


class InstructionFormCpuidIndexPayloadOperandDeclaration(InstructionFormPayloadOperandDeclaration):
    """An index of the CPUID `leaf`."""

    kind: Literal["cpuid_index"]
    leaf: SpecificationReferenceDeclaration
