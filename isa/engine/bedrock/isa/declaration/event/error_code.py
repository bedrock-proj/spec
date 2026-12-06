"""`error_code.yaml`: the error code an event leaves in its frame."""

from bedrock.declaration.directory import DirectoryDeclaration
from bedrock.declaration.latex_string import LatexString
from bedrock.declaration.layout.field.main import BitLayoutFieldDeclaration
from bedrock.declaration.layout.main import BitLayoutDeclaration


class ProcessorEventErrorCodeDeclaration(DirectoryDeclaration):
    """The layout of the error code word an event writes."""

    FILE = "error_code.yaml"

    title: LatexString
    description: LatexString
    layout: BitLayoutDeclaration[BitLayoutFieldDeclaration]
