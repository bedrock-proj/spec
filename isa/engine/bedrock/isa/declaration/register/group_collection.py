"""`register.yaml` in `registers/`: the list of register groups."""

from bedrock.declaration.item_collection import GenericItemCollectionDeclaration
from bedrock.isa.declaration.register.group_directory import RegisterGroupDirectoryDeclaration


class RegisterGroupCollectionDeclaration(GenericItemCollectionDeclaration[RegisterGroupDirectoryDeclaration]):
    """The register groups of the base module, each read at its directory with its registers."""

    FILE = "register.yaml"
