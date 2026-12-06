"""The declaration of a directory: its own file there, if it has one, and its children."""

from typing import ClassVar

from bedrock.declaration.main import Declaration


class DirectoryDeclaration(Declaration):
    """A declaration that `load` reads at a directory. `FILE` is its file in that directory, or `None` for a
    declaration made of children only."""

    FILE: ClassVar[str | None]
