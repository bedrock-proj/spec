"""The errors of every declaration file that failed in one reading."""

from pydantic import ValidationError


class DeclarationLoadError(ExceptionGroup[ValidationError]):
    """Each `ValidationError` is one file's, and carries a note with that file's path."""
