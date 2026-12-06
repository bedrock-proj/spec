"""DWARF numbers for control registers."""

from typing import Literal

from bedrock.declaration.main import Declaration


class DwarfControlRegisterNumberDeclaration(Declaration):
    """Numbers from `number` up, a control register's at `number` plus its selector."""

    number: int
    control_registers: Literal["selector"]
