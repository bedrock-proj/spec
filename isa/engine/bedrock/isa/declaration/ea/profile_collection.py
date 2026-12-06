"""`profile.yaml` in `ea/`: the list of EA profiles."""

from typing import Generic, TypeVar

from bedrock.declaration.item_collection import GenericItemCollectionDeclaration
from bedrock.isa.declaration.ea.form.collection import GenericEaFormCollectionDeclaration
from bedrock.isa.declaration.ea.form.main import GenericEaFormDeclaration
from bedrock.isa.declaration.ea.profile import EaProfileDeclaration, GenericEaProfileDeclaration

ProfileT = TypeVar(
    "ProfileT",
    bound=GenericEaProfileDeclaration[GenericEaFormCollectionDeclaration[GenericEaFormDeclaration[object]]],
    covariant=True,
)


# A module closes this frame with its EA profile type.
class GenericEaProfileCollectionDeclaration(GenericItemCollectionDeclaration[ProfileT], Generic[ProfileT]):  # noqa: UP046
    """The EA profiles of a module, each read at its directory."""

    FILE = "profile.yaml"


class EaProfileCollectionDeclaration(GenericEaProfileCollectionDeclaration[EaProfileDeclaration]):
    """The EA profiles of a module that adds no EA form words (the base module, VECTOR)."""
