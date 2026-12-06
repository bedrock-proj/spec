"""The directory of the declaration being validated, and the errors of every file read so far."""

from dataclasses import dataclass
from pathlib import Path
from typing import Self, cast

from pydantic import ValidationError, ValidationInfo

# The key under which a reading puts itself into the validation context of each file it validates.
_KEY = "bedrock.declaration.reading"

# The type of the error a child field raises when its child failed. The child's own errors are in `errors`; this one is
# dropped from its parent's.
CHILD_FAILED = "declaration_child_failed"


@dataclass(frozen=True)
class DeclarationReading:
    """`directory` is where the declaration being validated sits; `errors` collects each failed file's errors."""

    directory: Path
    errors: list[ValidationError]

    def context(self) -> dict[str, object]:
        """A new validation context for one file, holding this reading."""
        return {_KEY: self}

    def below(self, directory: str) -> Self:
        """The reading of `directory`, relative to this one, with the same errors."""
        return type(self)(self.directory / directory, self.errors)

    @classmethod
    def of(cls, info: ValidationInfo) -> Self | None:
        """The reading in the validation context, if any."""
        if info.context is None:
            return None
        return cast(dict[str, Self | None], info.context).get(_KEY)
