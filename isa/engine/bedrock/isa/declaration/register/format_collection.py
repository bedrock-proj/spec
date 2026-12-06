"""`format.yaml` in `registers/formats/`: the list of register formats."""

from bedrock.declaration.item_collection import GenericItemCollectionDeclaration
from bedrock.isa.declaration.register.format import RegisterFormatDeclaration


class RegisterFormatCollectionDeclaration(GenericItemCollectionDeclaration[RegisterFormatDeclaration]):
    """The register formats, each read at its directory."""

    FILE = "format.yaml"
