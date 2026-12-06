"""A place that names one of the instruction's root `operands`."""

from typing import Annotated

from pydantic import AfterValidator, ValidationInfo

from bedrock.isa.declaration.instruction.operand_scope import InstructionOperandScope


def name_an_operand(name: str, info: ValidationInfo) -> str:
    """Check `name` against the scope the instruction root opened, and mark it used. Without a scope, skip."""
    scope = InstructionOperandScope.of(info)
    if scope is None:
        return name
    if name not in scope.names:
        raise ValueError(f"not an operand of the instruction: {name!r}")
    scope.used.add(name)
    return name


type InstructionOperandName = Annotated[str, AfterValidator(name_an_operand)]
