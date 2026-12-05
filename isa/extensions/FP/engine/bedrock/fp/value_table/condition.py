"""FloatConditions: the floating-point compare conditions and their encodings."""

from bedrock.declaration.tree.node.declaration.file import FileDeclarationNode
from bedrock.declaration.unparsed import Unparsed


class FloatConditions(FileDeclarationNode[Unparsed]):
    file_name = "float_condition.yaml"
