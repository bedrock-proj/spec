"""How a memory EA form makes its address."""

from bedrock.declaration.main import Declaration
from bedrock.isa.declaration.ea.form.address.term import EaFormAddressTermDeclaration


class EaFormAddressDeclaration(Declaration):
    """The base, the index and the segment of the address. A form without a base has a base of 0; `{}` is the absolute
    form's address."""

    base: EaFormAddressTermDeclaration | None = None
    index: EaFormAddressTermDeclaration | None = None
    segment: EaFormAddressTermDeclaration | None = None
