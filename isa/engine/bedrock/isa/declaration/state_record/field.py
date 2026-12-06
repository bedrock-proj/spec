"""A field of a state record slot layout."""

from typing import Literal

from bedrock.declaration.layout.field.main import GenericBitLayoutFieldDeclaration


class StateRecordBitLayoutFieldDeclaration(GenericBitLayoutFieldDeclaration[Literal["presence", "value"]]):
    """A field that saves the `value` of the state `state` names, or `presence` bits for the slots `slots` names, by
    their expanded slot names (D13), with their value after reset (`initial`)."""
