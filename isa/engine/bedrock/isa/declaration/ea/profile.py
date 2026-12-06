"""`profile.yaml`: an effective-address profile."""

from bedrock.declaration.latex_string import LatexString
from bedrock.declaration.main import Declaration
from bedrock.declaration.reference import SpecificationReferenceDeclaration


class EaProfileDeclaration(Declaration):
    """An effective-address profile: the width of its compact form and the event an invalid form raises."""

    description: LatexString
    compact_bits: int
    default_event: SpecificationReferenceDeclaration
