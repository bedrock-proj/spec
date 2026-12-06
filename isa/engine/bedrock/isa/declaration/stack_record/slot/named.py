"""A stack record slot with its own name."""

from bedrock.declaration.latex_string import LatexString
from bedrock.declaration.main import Declaration


class StackRecordNamedSlotDeclaration(Declaration):
    """A slot the record names and describes itself."""

    name: str
    description: LatexString
