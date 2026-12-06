"""`relocation.yaml` in `relocations/`: the list of relocations."""

from bedrock.declaration.item_collection import GenericItemCollectionDeclaration
from bedrock.elf.declaration.relocation.main import RelocationDeclaration


class RelocationCollectionDeclaration(GenericItemCollectionDeclaration[RelocationDeclaration]):
    """The relocations, each read at its directory."""

    FILE = "relocation.yaml"
