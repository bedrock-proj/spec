"""ArrayIndex: which element of an array declaration such as `R{n}` a declaration is."""

from dataclasses import dataclass


@dataclass(frozen=True)
class ArrayIndex:
    variable: str
    value: int
    first_value: int
    """The smallest value of the array. An element's offset in the array is `value - first_value`."""
