"""A field that selects an entry of a table."""

from collections.abc import Sequence
from typing import Literal

from bedrock.declaration.reference import SpecificationReferenceDeclaration
from bedrock.declaration.set import ScalarSetDeclaration
from bedrock.isa.declaration.instruction.form.field.main import InstructionFormFieldDeclaration


class InstructionFormTableFieldDeclaration(InstructionFormFieldDeclaration):
    """An entry of `table` by its value. `allowed` names the valid entries, a range in table order, and `excluded`
    names entries left out. Without either, every entry of the table is valid."""

    kind: Literal["table"]
    table: SpecificationReferenceDeclaration
    allowed: ScalarSetDeclaration[str] | None = None
    excluded: Sequence[str] = ()
