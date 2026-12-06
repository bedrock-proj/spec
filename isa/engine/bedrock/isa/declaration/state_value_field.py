"""A layout field that holds a copy of processor state."""

from typing import Literal

from bedrock.declaration.layout.field.described import DescribedBitLayoutFieldDeclaration
from bedrock.declaration.reference import SpecificationReferenceDeclaration


class StateValueBitLayoutFieldDeclaration(DescribedBitLayoutFieldDeclaration):
    """A field that saves the value of the register or hidden state `state` names (event frames, state records)."""

    kind: Literal["value"]
    state: SpecificationReferenceDeclaration
