"""`{start, end}`: both ends included."""

from bedrock.declaration.main import Declaration


class InclusiveRangeDeclaration[BoundT](Declaration):
    """The values from `start` to `end`, both included. A bound is an integer or a name.

    Without `end`, the range runs to the last value of its domain.
    """

    start: BoundT
    end: BoundT | None = None
