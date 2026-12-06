"""An EA form whose payload is a floating-point immediate."""

from typing import Literal

from bedrock.isa.declaration.ea.form.immediate import GenericEaImmediateFormDeclaration


class EaFloatImmediateFormDeclaration(GenericEaImmediateFormDeclaration[Literal["float_immediate"]]):
    """A floating-point immediate form. The payload converts to the operation format."""
