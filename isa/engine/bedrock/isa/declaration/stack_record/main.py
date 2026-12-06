"""`stack_record.yaml`: a record that instructions push to and pop from the stack."""

from collections.abc import Sequence

from bedrock.declaration.latex_string import LatexString
from bedrock.declaration.main import Declaration
from bedrock.isa.declaration.stack_record.slot.main import StackRecordSlotDeclaration


class StackRecordDeclaration(Declaration):
    """A stack record: its alignment in bytes and its slots in order."""

    title: LatexString
    description: LatexString
    align: int
    slots: Sequence[StackRecordSlotDeclaration]
