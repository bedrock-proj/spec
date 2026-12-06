"""`code_model.yaml` in `code_models/`: the list of code models."""

from bedrock.declaration.item_collection import GenericItemCollectionDeclaration
from bedrock.elf.declaration.code_model import CodeModelDeclaration


class CodeModelCollectionDeclaration(GenericItemCollectionDeclaration[CodeModelDeclaration]):
    """The code models, each read at its directory."""

    FILE = "code_model.yaml"
