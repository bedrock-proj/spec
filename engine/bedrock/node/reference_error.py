"""A reference that the specification tree does not resolve."""

from typing import LiteralString


class SpecificationReferenceError(LookupError):
    """`kind` names how the reference fails, as the type of its failure."""

    def __init__(self, kind: LiteralString, message: str) -> None:
        super().__init__(message)
        self.kind: LiteralString = kind
