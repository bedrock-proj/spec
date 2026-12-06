"""The failures of one stage of building or checking the specification tree."""

from collections.abc import Iterable
from typing import Self

from pydantic import ValidationError
from pydantic_core import InitErrorDetails, PydanticCustomError

from bedrock.node.failure import NodeFailure


class SpecificationTreeError(ExceptionGroup[ValidationError]):
    """Each `ValidationError` holds the failures of one file, and carries a note with that file's path, as a
    `DeclarationLoadError` does."""

    @classmethod
    def of(cls, message: str, failures: Iterable[NodeFailure]) -> Self | None:
        """The error of the failures, one `ValidationError` for each file in the order the failures come, or `None`
        when there are none. A failure that comes twice is reported once."""
        files: dict[str, list[InitErrorDetails]] = {}
        for failure in dict.fromkeys(failures):
            detail: InitErrorDetails = {
                "type": PydanticCustomError(failure.kind, "{message}", {"message": failure.message}),
                "loc": (),
                "input": failure.input,
            }
            files.setdefault(str(failure.file), []).append(detail)
        if not files:
            return None
        errors: list[ValidationError] = []
        for file, details in files.items():
            error = ValidationError.from_exception_data(file, details)
            error.add_note(file)
            errors.append(error)
        return cls(message, errors)
