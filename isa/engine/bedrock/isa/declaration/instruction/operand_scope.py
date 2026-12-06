"""The operand names of the instruction being validated, and the names its places have used."""

from dataclasses import dataclass, field
from typing import Self, cast

from pydantic import ValidationInfo

# The key under which the instruction root puts its scope into the validation context.
_KEY = "bedrock.isa.instruction.operand_scope"


@dataclass
class InstructionOperandScope:
    """`names` are the instruction's root `operands`; `used` are those a place has named so far."""

    names: frozenset[str]
    used: set[str] = field(default_factory=set[str])

    @classmethod
    def open(cls, info: ValidationInfo, names: frozenset[str]) -> None:
        """Put a new scope of `names` into the validation context, when there is a context."""
        if info.context is not None:
            cast(dict[str, object], info.context)[_KEY] = cls(names)

    @classmethod
    def close(cls, info: ValidationInfo) -> None:
        """Take the scope out of the validation context, when there is one."""
        if info.context is not None:
            cast(dict[str, object], info.context).pop(_KEY, None)

    @classmethod
    def of(cls, info: ValidationInfo) -> Self | None:
        """The scope the instruction root put into the validation context, if any."""
        if info.context is None:
            return None
        return cast(dict[str, Self | None], info.context).get(_KEY)
