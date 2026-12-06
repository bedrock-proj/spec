"""`float_condition.yaml`: the conditions a floating-point comparison tests."""

from bedrock.declaration.directory import DirectoryDeclaration
from bedrock.declaration.list_collection import ListCollection
from bedrock.declaration.named_value import NamedValueDeclaration


class FloatConditionDeclaration(DirectoryDeclaration):
    """The floating-point conditions, each a value with its name."""

    FILE = "float_condition.yaml"

    conditions: ListCollection[NamedValueDeclaration]
