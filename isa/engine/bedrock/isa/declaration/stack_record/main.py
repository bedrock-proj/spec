"""`stack_record.yaml`: a record that instructions push to and pop from the stack."""

from collections.abc import Sequence

from bedrock.declaration.directory import DirectoryDeclaration
from bedrock.declaration.latex_string import LatexString
from bedrock.isa.declaration.stack_record.slot.main import StackRecordSlotDeclaration


class StackRecordDeclaration(DirectoryDeclaration):
    """A stack record: its alignment in bytes and its slots in order."""

    FILE = "stack_record.yaml"

    title: LatexString
    description: LatexString
    align: int
    slots: Sequence[StackRecordSlotDeclaration]
