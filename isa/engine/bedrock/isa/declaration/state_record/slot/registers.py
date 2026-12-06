"""A state record slot for each register of a set."""

from bedrock.declaration.main import Declaration
from bedrock.declaration.reference_set.main import SpecificationReferenceSetDeclaration


class StateRecordRegistersSlotDeclaration(Declaration):
    """One slot for each register `registers` names; each slot takes its register's name."""

    registers: SpecificationReferenceSetDeclaration
