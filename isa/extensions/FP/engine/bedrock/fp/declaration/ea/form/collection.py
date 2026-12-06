"""`form.yaml` in an EA profile directory of FP: the list of its forms."""

from bedrock.fp.declaration.ea.form.main import EaFormDeclaration
from bedrock.isa.declaration.ea.form.collection import GenericEaFormCollectionDeclaration


class EaFormCollectionDeclaration(GenericEaFormCollectionDeclaration[EaFormDeclaration]):
    """The forms of an EA profile of FP."""
