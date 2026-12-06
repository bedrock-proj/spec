"""A relocation place in the payload of an EA form."""

from bedrock.declaration.main import Declaration
from bedrock.declaration.reference import SpecificationReferenceDeclaration


class RelocationFormPlaceDeclaration(Declaration):
    """The payload of the EA form `form` names."""

    form: SpecificationReferenceDeclaration
