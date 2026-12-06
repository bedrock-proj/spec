"""`profile.yaml`: an effective-address profile."""

from bedrock.declaration.directory import DirectoryDeclaration
from bedrock.declaration.latex_string import LatexString
from bedrock.declaration.reference import SpecificationReferenceDeclaration


class EaProfileDeclaration(DirectoryDeclaration):
    """An effective-address profile: the width of its compact form and the event an invalid form raises."""

    FILE = "profile.yaml"

    description: LatexString
    compact_bits: int
    default_event: SpecificationReferenceDeclaration
