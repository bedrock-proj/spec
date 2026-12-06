"""`state_record.yaml`: a record that saves and restores processor state."""

from collections.abc import Sequence

from bedrock.declaration.directory import DirectoryDeclaration
from bedrock.declaration.latex_string import LatexString
from bedrock.isa.declaration.state_record.slot.main import StateRecordSlotDeclaration


class StateRecordDeclaration(DirectoryDeclaration):
    """A state record: its alignment in bytes and its slots in order."""

    FILE = "state_record.yaml"

    title: LatexString
    description: LatexString
    align: int
    slots: Sequence[StateRecordSlotDeclaration]
