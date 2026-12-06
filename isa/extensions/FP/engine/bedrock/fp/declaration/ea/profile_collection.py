"""`profile.yaml` in FP's `ea/`: the list of its EA profiles."""

from bedrock.fp.declaration.ea.profile import EaProfileDeclaration
from bedrock.isa.declaration.ea.profile_collection import GenericEaProfileCollectionDeclaration


class EaProfileCollectionDeclaration(GenericEaProfileCollectionDeclaration[EaProfileDeclaration]):
    """The EA profiles of FP."""
