"""The directory of the declaration being validated, the errors of every file read so far, and the validation context
of one file, which collects the references written in it."""

from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Self, cast

from pydantic import ValidationError, ValidationInfo

# `SpecificationReferenceDeclaration` is a `Declaration`, whose module imports this one. This module names it only in
# annotations, which are quoted.
if TYPE_CHECKING:
    from bedrock.declaration.reference import SpecificationReferenceDeclaration

# The key under which a reading puts itself into the validation context of each file it validates.
_KEY = "bedrock.declaration.reading"
# The key of the list to which each reference validated in the file adds itself.
_REFERENCES = "bedrock.declaration.references"

# The type of the error a child field raises when its child failed. The child's own errors are in `errors`; this one is
# dropped from its parent's.
CHILD_FAILED = "declaration_child_failed"


@dataclass(frozen=True)
class DeclarationReading:
    """`directory` is where the declaration being validated sits; `errors` collects each failed file's errors."""

    directory: Path
    errors: list[ValidationError]

    def context(self, references: list["SpecificationReferenceDeclaration"]) -> dict[str, object]:
        """A new validation context for one file, holding this reading and `references`, to which each reference
        validated in the file adds itself."""
        return {_KEY: self, _REFERENCES: references}

    def below(self, directory: str) -> Self:
        """The reading of `directory`, relative to this one, with the same errors."""
        return type(self)(self.directory / directory, self.errors)

    @classmethod
    def of(cls, info: ValidationInfo) -> Self | None:
        """The reading in the validation context, if any."""
        if info.context is None:
            return None
        return cast(dict[str, Self | None], info.context).get(_KEY)

    @staticmethod
    def references(info: ValidationInfo) -> list["SpecificationReferenceDeclaration"] | None:
        """The list of the references of the file being validated, if a reading validates it."""
        if info.context is None:
            return None
        return cast(dict[str, list["SpecificationReferenceDeclaration"] | None], info.context).get(_REFERENCES)
