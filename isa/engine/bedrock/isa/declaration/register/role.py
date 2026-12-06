"""The roles the base module gives a register."""

from typing import Literal

# A module that adds a role closes the single register frame with a wider union.
type RegisterRole = Literal[
    "code_segment", "data_segment", "flags", "program_counter", "stack_pointer", "stack_segment"
]
