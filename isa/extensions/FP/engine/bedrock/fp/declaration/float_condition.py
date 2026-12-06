"""`float_condition.yaml`: the conditions a floating-point comparison tests."""

from bedrock.declaration.list_collection import ListCollection
from bedrock.declaration.main import Declaration
from bedrock.declaration.named_value import NamedValueDeclaration


class FloatConditionDeclaration(Declaration):
    """The floating-point conditions, each a value with its name."""

    conditions: ListCollection[NamedValueDeclaration]
