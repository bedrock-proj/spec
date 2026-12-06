"""A field of an EA form that selects a size."""

from typing import Literal

from bedrock.declaration.layout.field.main import BitLayoutFieldDeclaration
from bedrock.declaration.reference import SpecificationReferenceDeclaration
from bedrock.declaration.set import ScalarSetDeclaration


class EaFormSizeBitLayoutFieldDeclaration(BitLayoutFieldDeclaration):
    """A field that selects a size by the encoding `table` gives. `allowed` names the sizes of the table that are valid;
    a range runs in table order. Without it, every size of the table is valid."""

    kind: Literal["size"]
    table: SpecificationReferenceDeclaration
    allowed: ScalarSetDeclaration[str] | None = None
