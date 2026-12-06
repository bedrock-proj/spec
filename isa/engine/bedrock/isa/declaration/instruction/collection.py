"""`instruction.yaml` in `instructions/`: the list of instructions."""

from typing import Generic, TypeVar

from bedrock.declaration.item_collection import GenericItemCollectionDeclaration
from bedrock.isa.declaration.instruction.form.fixed import GenericInstructionFormFixedOperandDeclaration
from bedrock.isa.declaration.instruction.form.main import GenericInstructionFormDeclaration
from bedrock.isa.declaration.instruction.form.payload import GenericInstructionFormPayloadOperandDeclaration
from bedrock.isa.declaration.instruction.main import GenericInstructionDeclaration, InstructionDeclaration

InstructionT = TypeVar(
    "InstructionT",
    bound=GenericInstructionDeclaration[
        GenericInstructionFormDeclaration[
            GenericInstructionFormFixedOperandDeclaration[object],
            GenericInstructionFormPayloadOperandDeclaration[object],
        ]
    ],
    covariant=True,
)


# A module closes this frame with its instruction type.
class GenericInstructionCollectionDeclaration(
    GenericItemCollectionDeclaration[InstructionT],
    Generic[InstructionT],  # noqa: UP046
):
    """The instructions of a module, each read at its directory."""

    FILE = "instruction.yaml"


class InstructionCollectionDeclaration(GenericInstructionCollectionDeclaration[InstructionDeclaration]):
    """The instructions of a module whose instructions are the base module's type (the base module, CFI, WAIT)."""
