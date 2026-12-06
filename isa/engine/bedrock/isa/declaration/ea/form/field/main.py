"""A field of an EA form's encoding: a register field or a size field."""

from typing import Annotated

from pydantic import Discriminator, Tag

from bedrock.declaration.key_discriminator import KeyDiscriminator
from bedrock.isa.declaration.ea.form.field.register import EaFormRegisterBitLayoutFieldDeclaration
from bedrock.isa.declaration.ea.form.field.size import EaFormSizeBitLayoutFieldDeclaration

type EaFormBitLayoutFieldDeclaration = Annotated[
    Annotated[EaFormRegisterBitLayoutFieldDeclaration, Tag("group")]
    | Annotated[EaFormSizeBitLayoutFieldDeclaration, Tag("size")],
    Discriminator(KeyDiscriminator({"group": EaFormRegisterBitLayoutFieldDeclaration}, default="size")),
]
