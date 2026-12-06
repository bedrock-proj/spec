"""A state record field that says which slots a record holds."""

from typing import Literal

from bedrock.declaration.layout.field.described import DescribedBitLayoutFieldDeclaration
from bedrock.declaration.range import InclusiveRangeDeclaration


class StateRecordPresenceBitLayoutFieldDeclaration(DescribedBitLayoutFieldDeclaration):
    """Presence bits for the slots `slots` names, by their expanded slot names, and their value after reset."""

    kind: Literal["presence"]
    slots: str | InclusiveRangeDeclaration[str]
    initial: int
