"""`code_model.yaml` under `code_models/<name>/`: one code model."""

from collections.abc import Sequence

from bedrock.declaration.directory import DirectoryDeclaration
from bedrock.declaration.reference import SpecificationReferenceDeclaration


class CodeModelDeclaration(DirectoryDeclaration):
    """The relocations code of this model uses."""

    FILE = "code_model.yaml"

    relocations: Sequence[SpecificationReferenceDeclaration]
