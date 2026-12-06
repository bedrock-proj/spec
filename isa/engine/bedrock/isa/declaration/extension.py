"""`extension.yaml` in an extension's directory: the extension itself."""

from collections.abc import Sequence

from bedrock.declaration.latex_string import LatexString
from bedrock.declaration.main import Declaration
from bedrock.declaration.reference import SpecificationReferenceDeclaration


class ExtensionDeclaration(Declaration):
    """An extension and the extensions it directly depends on. The base is never listed."""

    description: LatexString
    depends: Sequence[SpecificationReferenceDeclaration] = ()
