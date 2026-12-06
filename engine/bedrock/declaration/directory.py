"""The declaration of a directory: its own file there, if it has one, and its children."""

from collections.abc import Sequence
from typing import ClassVar

from pydantic import PrivateAttr

from bedrock.declaration.main import Declaration
from bedrock.declaration.reference import SpecificationReferenceDeclaration


class DirectoryDeclaration(Declaration):
    """A declaration that `load` reads at a directory. `FILE` is its file in that directory, or `None` for a
    declaration made of children only."""

    FILE: ClassVar[str | None]

    # `None` until `hold` takes the references of the declaration's file.
    _references: tuple[SpecificationReferenceDeclaration, ...] | None = PrivateAttr(default=None)

    @property
    def references(self) -> Sequence[SpecificationReferenceDeclaration]:
        """The references written in this declaration's own file, in the order they were validated: none for a
        declaration with no file, or one validated without a directory. A child's references are the child's."""
        return () if self._references is None else self._references

    def hold(self, references: Sequence[SpecificationReferenceDeclaration]) -> None:
        """Take `references` as the references written in this declaration's own file. `read_declaration` and
        `validate` call it once, when they have validated the file; a second call raises `ValueError`."""
        if self._references is not None:
            raise ValueError("the declaration already holds the references of its file")
        self._references = tuple(references)
