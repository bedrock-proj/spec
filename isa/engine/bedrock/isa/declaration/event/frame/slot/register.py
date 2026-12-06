"""An event frame slot that saves a register."""

from pydantic import Field

from bedrock.declaration.main import Declaration
from bedrock.declaration.reference import SpecificationReferenceDeclaration


class ProcessorEventFrameRegisterSlotDeclaration(Declaration):
    """A named slot holding the register `register` names."""

    name: str
    register_: SpecificationReferenceDeclaration = Field(alias="register")
