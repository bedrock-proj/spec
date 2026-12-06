"""A field of a state record slot layout."""

from typing import Annotated

from pydantic import Field

from bedrock.isa.declaration.state_record.field.presence import StateRecordPresenceBitLayoutFieldDeclaration
from bedrock.isa.declaration.state_value_field import StateValueBitLayoutFieldDeclaration

type StateRecordBitLayoutFieldDeclaration = Annotated[
    StateValueBitLayoutFieldDeclaration | StateRecordPresenceBitLayoutFieldDeclaration, Field(discriminator="kind")
]
