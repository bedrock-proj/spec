"""Text written in the assembly language."""

from bedrock.declaration.string import DeclarationString


class AssemblyString(DeclarationString):
    """Assembly source text: one or more statements. Reading it keeps the text; nothing parses its instructions yet."""

    __slots__ = ()
