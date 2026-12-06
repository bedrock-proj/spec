"""A state record slot written as a layout."""

from bedrock.declaration.layout.main import GenericBitLayoutDeclaration
from bedrock.declaration.main import Declaration
from bedrock.isa.declaration.state_record.field.main import StateRecordBitLayoutFieldDeclaration


class StateRecordLayoutSlotDeclaration(Declaration):
    """A named slot whose fields hold saved state or presence bits."""

    name: str
    layout: GenericBitLayoutDeclaration[StateRecordBitLayoutFieldDeclaration]
