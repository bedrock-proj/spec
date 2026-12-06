"""Another mnemonic for an instruction with one operand fixed."""

from bedrock.declaration.main import Declaration


class InstructionAliasDeclaration(Declaration):
    """The mnemonic `name` stands for the instruction with `operand` set to `value`, a name from the table of that
    operand's field."""

    name: str
    operand: str
    value: str
