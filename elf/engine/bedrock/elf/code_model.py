"""CodeModel: one code model."""

from bedrock.declaration.tree.node.collection import CollectionNode
from bedrock.declaration.tree.node.declaration import DeclarationNode
from bedrock.declaration.unparsed import Unparsed


class CodeModel(DeclarationNode[Unparsed]):
    file_name = "code_model.yaml"


class CodeModels(CollectionNode):
    directory_name = "code_models"
    list_file = "code_model.yaml"
    element = CodeModel
    addressed = True
