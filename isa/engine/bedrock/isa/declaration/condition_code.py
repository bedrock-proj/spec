"""`condition_code.yaml`: the condition codes."""

from collections.abc import Sequence

from bedrock.declaration.list_collection import ListCollection
from bedrock.declaration.main import Declaration
from bedrock.declaration.named_value import NamedValueDeclaration


class ConditionCodeNamedValueDeclaration(NamedValueDeclaration):
    """A condition code and the other names it goes by."""

    aliases: Sequence[str] = ()


class ConditionCodeDeclaration(Declaration):
    """The condition codes, each a value with its name."""

    conditions: ListCollection[ConditionCodeNamedValueDeclaration]
