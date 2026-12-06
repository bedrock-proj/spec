"""A set of nodes of the declaration tree: one reference, or members of one node."""

from typing import Annotated

from pydantic import Discriminator, Tag

from bedrock.declaration.key_discriminator import KeyDiscriminator
from bedrock.declaration.reference import SpecificationReferenceDeclaration
from bedrock.declaration.reference_set.member_set import SpecificationMemberSetDeclaration

# YAML writes one reference as a string and a member set as a mapping with `collection`.
type SpecificationReferenceSetDeclaration = Annotated[
    Annotated[SpecificationReferenceDeclaration, Tag("reference")]
    | Annotated[SpecificationMemberSetDeclaration, Tag("collection")],
    Discriminator(KeyDiscriminator({"collection": SpecificationMemberSetDeclaration}, default="reference")),
]
