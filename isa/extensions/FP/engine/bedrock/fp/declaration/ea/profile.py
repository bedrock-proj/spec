"""`profile.yaml` of FP: an EA profile with FP's forms."""

from bedrock.fp.declaration.ea.form.collection import EaFormCollectionDeclaration
from bedrock.isa.declaration.ea.profile import GenericEaProfileDeclaration


class EaProfileDeclaration(GenericEaProfileDeclaration[EaFormCollectionDeclaration]):
    """An EA profile of FP."""
