"""A size of VECTOR: a fixed number of bytes, or bytes an implementation parameter gives."""

from bedrock.declaration.main import Declaration
from bedrock.declaration.reference import SpecificationReferenceDeclaration
from bedrock.isa.declaration.size.operand import GenericOperandSizeDeclaration


class OperandSizeBytesDeclaration(Declaration):
    """The implementation parameter `field` that sets the size, and the size `unit` it counts in."""

    field: SpecificationReferenceDeclaration
    unit: SpecificationReferenceDeclaration


class OperandSizeDeclaration(GenericOperandSizeDeclaration[int | OperandSizeBytesDeclaration]):
    """A size of VECTOR."""
