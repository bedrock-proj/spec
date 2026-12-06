"""`extension.yaml` in an extension's directory: the extension itself."""

from collections.abc import Sequence

from bedrock.declaration.directory import DirectoryDeclaration
from bedrock.declaration.latex_string import LatexString
from bedrock.declaration.reference import SpecificationReferenceDeclaration


class ExtensionDeclaration(DirectoryDeclaration):
    """An extension and the extensions it directly depends on. The base is never listed."""

    FILE = "extension.yaml"

    description: LatexString
    depends: Sequence[SpecificationReferenceDeclaration] = ()
