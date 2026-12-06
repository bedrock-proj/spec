"""A field that selects an operation size."""

from typing import Literal

from bedrock.declaration.reference import SpecificationReferenceDeclaration
from bedrock.declaration.set import ScalarSetDeclaration
from bedrock.isa.declaration.instruction.form.field.main import InstructionFormFieldDeclaration


class InstructionFormSizeFieldDeclaration(InstructionFormFieldDeclaration):
    """A size by the encoding the size `table` gives. `allowed` names the sizes of the table that are valid; a range
    runs in table order. Without it, every size of the table is valid."""

    kind: Literal["size"]
    table: SpecificationReferenceDeclaration
    allowed: ScalarSetDeclaration[str] | None = None
