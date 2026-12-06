"""`size.yaml` of FP: the floating-point sizes and their tables."""

from bedrock.fp.declaration.size.operand import OperandSizeDeclaration
from bedrock.isa.declaration.size.main import GenericSizeDeclaration


class SizeDeclaration(GenericSizeDeclaration[OperandSizeDeclaration]):
    """FP's sizes."""
