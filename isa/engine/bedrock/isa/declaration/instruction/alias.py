"""Another mnemonic for an instruction with one operand fixed."""

from bedrock.declaration.main import Declaration
from bedrock.isa.declaration.instruction.operand_name import InstructionOperandName


class InstructionAliasDeclaration(Declaration):
    """The mnemonic `name` stands for the instruction with `operand` set to `value`, a name from the table of that
    operand's field."""

    name: str
    operand: InstructionOperandName
    value: str
