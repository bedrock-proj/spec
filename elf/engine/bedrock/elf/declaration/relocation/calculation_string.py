"""The value a relocation writes, written as an expression over the relocation's operands."""

from bedrock.declaration.string import DeclarationString


class RelocationCalculationString(DeclarationString):
    """An expression such as `symbol + addend - place`. Reading it keeps the text; nothing parses it yet."""

    __slots__ = ()
