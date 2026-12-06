"""`error_code.yaml`: the error code an event leaves in its frame."""

from bedrock.declaration.latex_string import LatexString
from bedrock.declaration.layout.field.main import BitLayoutFieldDeclaration
from bedrock.declaration.layout.main import BitLayoutDeclaration
from bedrock.declaration.main import Declaration


class ProcessorEventErrorCodeDeclaration(Declaration):
    """The layout of the error code word an event writes."""

    title: LatexString
    description: LatexString
    layout: BitLayoutDeclaration[BitLayoutFieldDeclaration]
