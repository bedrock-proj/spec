"""A layout field that says what its bits mean."""

from collections.abc import Sequence

from bedrock.declaration.latex_string import LatexString
from bedrock.declaration.layout.field.main import BitLayoutFieldDeclaration
from bedrock.declaration.named_value import NamedValueDeclaration


class DescribedBitLayoutFieldDeclaration(BitLayoutFieldDeclaration):
    """A field with its description and, when its values have names, those names. A context that adds keys (`kind`,
    `state`, ...) subclasses it."""

    description: LatexString
    values: Sequence[NamedValueDeclaration] | None = None
