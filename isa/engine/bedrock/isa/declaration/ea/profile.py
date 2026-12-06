"""`profile.yaml`: an effective-address profile."""

from typing import Annotated, Generic, TypeVar

from bedrock.declaration.child import Child
from bedrock.declaration.directory import DirectoryDeclaration
from bedrock.declaration.latex_string import LatexString
from bedrock.declaration.reference import SpecificationReferenceDeclaration
from bedrock.isa.declaration.ea.form.collection import EaFormCollectionDeclaration, GenericEaFormCollectionDeclaration
from bedrock.isa.declaration.ea.form.main import GenericEaFormDeclaration

FormCollectionT = TypeVar(
    "FormCollectionT", bound=GenericEaFormCollectionDeclaration[GenericEaFormDeclaration[object]], covariant=True
)


# A module closes this frame with its form list.
class GenericEaProfileDeclaration(DirectoryDeclaration, Generic[FormCollectionT]):  # noqa: UP046
    """An effective-address profile: the width of its compact form, the event an invalid form raises, and its forms,
    listed beside it."""

    FILE = "profile.yaml"

    description: LatexString
    compact_bits: int
    default_event: SpecificationReferenceDeclaration
    forms: Annotated[FormCollectionT, Child(".")]


class EaProfileDeclaration(GenericEaProfileDeclaration[EaFormCollectionDeclaration]):
    """An EA profile of a module that adds no EA form words (the base module, VECTOR)."""
