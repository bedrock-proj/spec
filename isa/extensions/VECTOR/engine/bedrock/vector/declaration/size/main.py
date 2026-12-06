"""`size.yaml` of VECTOR: the vector and predicate sizes."""

from bedrock.isa.declaration.size.main import GenericSizeDeclaration
from bedrock.vector.declaration.size.operand import OperandSizeDeclaration


class SizeDeclaration(GenericSizeDeclaration[OperandSizeDeclaration]):
    """VECTOR's sizes. They have no size table."""
