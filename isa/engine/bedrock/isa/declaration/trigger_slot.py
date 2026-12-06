"""`trigger_slot.yaml`: the words of a debug trigger slot."""

from bedrock.declaration.directory import DirectoryDeclaration
from bedrock.declaration.latex_string import LatexString
from bedrock.declaration.layout.field.main import BitLayoutFieldDeclaration
from bedrock.declaration.layout.main import BitLayoutDeclaration
from bedrock.declaration.list_collection import ListCollection
from bedrock.declaration.main import Declaration


class TriggerSlotWordDeclaration(Declaration):
    """A word of a trigger slot: the bank that selects it and, when its bits have fields, its layout."""

    name: str
    bank: int
    description: LatexString
    layout: BitLayoutDeclaration[BitLayoutFieldDeclaration] | None = None


class TriggerSlotDeclaration(DirectoryDeclaration):
    """The words every trigger slot has."""

    FILE = "trigger_slot.yaml"

    words: ListCollection[TriggerSlotWordDeclaration]
