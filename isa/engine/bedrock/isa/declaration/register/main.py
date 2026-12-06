"""`register.yaml`: a single register or numbered registers."""

from typing import Annotated

from pydantic import Discriminator, Tag

from bedrock.declaration.key_discriminator import KeyDiscriminator
from bedrock.isa.declaration.register.numbered import NumberedRegisterDeclaration
from bedrock.isa.declaration.register.single import SingleRegisterDeclaration

# A module closes this with its own single register; numbered registers have no module keys. `array` marks numbered
# registers.
type GenericRegisterDeclaration[SingleT] = Annotated[
    Annotated[SingleT, Tag("single")] | Annotated[NumberedRegisterDeclaration, Tag("array")],
    Discriminator(KeyDiscriminator({"array": NumberedRegisterDeclaration}, default="single")),
]

type RegisterDeclaration = GenericRegisterDeclaration[SingleRegisterDeclaration]
