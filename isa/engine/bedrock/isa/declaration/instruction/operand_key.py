"""A key of the instruction root's `operands`: an operand name, which is never the reserved word."""

from typing import Annotated

from pydantic import AfterValidator


def _not_reserved(name: str) -> str:
    if name == "computed":
        raise ValueError("`computed` is a reserved word, not an operand name")
    return name


type InstructionOperandKey = Annotated[str, AfterValidator(_not_reserved)]
