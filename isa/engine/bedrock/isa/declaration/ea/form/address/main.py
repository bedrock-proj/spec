"""How a memory EA form makes its address: the base, the index and the segment."""

from typing import Annotated

from pydantic import Discriminator, Tag

from bedrock.declaration.key_discriminator import KeyDiscriminator
from bedrock.declaration.layout.field.letter import BitLayoutFieldLetter
from bedrock.declaration.main import Declaration
from bedrock.isa.declaration.ea.form.address.field_term import EaFormAddressFieldTermDeclaration
from bedrock.isa.declaration.ea.form.address.register_term import EaFormAddressRegisterTermDeclaration


class EaFormAddressSegmentDeclaration(Declaration):
    """The segment register a field of the form selects, by its letter."""

    field: BitLayoutFieldLetter


class EaFormAddressDeclaration(Declaration):
    """The terms of the address. A form without a base has a base of 0; `{}` is the absolute form's address."""

    base: (
        Annotated[
            Annotated[EaFormAddressFieldTermDeclaration, Tag("field")]
            | Annotated[EaFormAddressRegisterTermDeclaration, Tag("register")],
            Discriminator(
                KeyDiscriminator(
                    {"field": EaFormAddressFieldTermDeclaration, "register": EaFormAddressRegisterTermDeclaration}
                )
            ),
        ]
        | None
    ) = None
    index: EaFormAddressFieldTermDeclaration | None = None
    segment: EaFormAddressSegmentDeclaration | None = None
