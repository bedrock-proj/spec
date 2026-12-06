"""An encoding of an EA form."""

from bedrock.declaration.bit_string import BitString
from bedrock.declaration.main import Declaration


class EaFormVariantDeclaration(Declaration):
    """The descriptor bits that select the form; its letters are the form's fields. `descriptor_bytes` is the length of
    a descriptor longer than the compact one."""

    encoding: BitString
    descriptor_bytes: int | None = None
