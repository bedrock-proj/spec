from __future__ import annotations

from enum import StrEnum


class FlagEffect(StrEnum):
    """Effect on one FLAGS bit. computed means the instruction body in Sail supplies the value."""

    ZERO = "zero"
    ONE = "one"
    UNCHANGED = "unchanged"
    COMPUTED = "computed"


# A FLAGS field name to its effect. The names are checked against the fields of the flags register.
Flags = dict[str, FlagEffect]
