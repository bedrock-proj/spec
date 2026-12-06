"""`code_model.yaml` under `code_models/<name>/`: one code model."""

from collections.abc import Sequence

from bedrock.declaration.main import Declaration
from bedrock.declaration.reference import SpecificationReferenceDeclaration


class CodeModelDeclaration(Declaration):
    """The relocations code of this model uses."""

    relocations: Sequence[SpecificationReferenceDeclaration]
