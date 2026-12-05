"""Closed architectural Role enum resolved from `role:` declarations (D6)."""

from __future__ import annotations

from enum import StrEnum


class Role(StrEnum):
    """Engine-recognized roles bound to declarations via YAML `role:` fields."""

    PROGRAM_COUNTER = "program_counter"
    STACK_POINTER = "stack_pointer"
    CODE_SEGMENT = "code_segment"
    STACK_SEGMENT = "stack_segment"
    DATA_SEGMENT = "data_segment"
    FLAGS = "flags"
    FFLAGS = "fflags"
    ABSOLUTE = "absolute"
