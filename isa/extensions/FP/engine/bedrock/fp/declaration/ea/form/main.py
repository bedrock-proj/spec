"""An EA form of FP: the base kinds and `float_immediate`."""

from typing import Literal

from bedrock.isa.declaration.ea.form.main import EaFormKind, GenericEaFormDeclaration


class EaFormDeclaration(GenericEaFormDeclaration[EaFormKind | Literal["float_immediate"]]):
    """An EA form of FP; a `float_immediate` payload converts to the operation format."""
