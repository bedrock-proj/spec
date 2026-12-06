"""`form.yaml` in an EA profile directory: the list of its forms."""

from typing import Generic, TypeVar

from bedrock.declaration.item_collection import GenericItemCollectionDeclaration
from bedrock.isa.declaration.ea.form.main import EaFormDeclaration, GenericEaFormDeclaration

FormT = TypeVar("FormT", bound=GenericEaFormDeclaration[object], covariant=True)


# A module closes this frame with its EA form type.
class GenericEaFormCollectionDeclaration(GenericItemCollectionDeclaration[FormT], Generic[FormT]):  # noqa: UP046
    """The forms of an EA profile, each read at its directory."""

    FILE = "form.yaml"


class EaFormCollectionDeclaration(GenericEaFormCollectionDeclaration[EaFormDeclaration]):
    """The forms of an EA profile of a module that adds no EA form words (the base module, VECTOR)."""
