"""A floating-point size: a size and the IEEE 754 format of a value of that size."""

from typing import Literal

from bedrock.isa.declaration.size.operand import OperandSizeDeclaration as IsaOperandSizeDeclaration


class OperandSizeDeclaration(IsaOperandSizeDeclaration):
    """A size whose values are in an IEEE 754 binary format."""

    format: Literal["binary16", "binary32", "binary64"]
