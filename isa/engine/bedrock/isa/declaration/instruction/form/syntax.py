"""A form's `syntax`: the assembly text, with a place for each operand."""

from typing import Annotated

from pydantic import AfterValidator, ValidationInfo

from bedrock.declaration.format_string import FormatString
from bedrock.isa.declaration.instruction.operand_name import name_an_operand


def _name_operands(syntax: FormatString, info: ValidationInfo) -> FormatString:
    for name in syntax.places():
        name_an_operand(name, info)
    return syntax


type InstructionFormSyntax = Annotated[FormatString, AfterValidator(_name_operands)]
