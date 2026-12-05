"""ConditionCodes: the condition codes and their encodings."""

from bedrock.declaration.tree.node.declaration.file import FileDeclarationNode
from bedrock.declaration.unparsed import Unparsed


class ConditionCodes(FileDeclarationNode[Unparsed]):
    file_name = "condition_code.yaml"
