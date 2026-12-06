"""`state_record.yaml`: a record that saves and restores processor state."""

from collections.abc import Sequence

from bedrock.declaration.latex_string import LatexString
from bedrock.declaration.main import Declaration
from bedrock.isa.declaration.state_record.slot.main import StateRecordSlotDeclaration


class StateRecordDeclaration(Declaration):
    """A state record: its alignment in bytes and its slots in order."""

    title: LatexString
    description: LatexString
    align: int
    slots: Sequence[StateRecordSlotDeclaration]
