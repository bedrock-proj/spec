"""`size.yaml` of VECTOR as a node: sizes whose bytes an implementation parameter can give."""

from collections.abc import Iterator
from dataclasses import dataclass

from bedrock.declaration.layout.field.main import GenericBitLayoutFieldDeclaration
from bedrock.isa.declaration.size.operand import GenericOperandSizeDeclaration
from bedrock.isa.node.size.main import SizeNode as IsaSizeNode
from bedrock.node.reference import NodeReference
from bedrock.vector.declaration.size.operand import OperandSizeBytesDeclaration


@dataclass(frozen=True, slots=True, kw_only=True)
class SizeNode(IsaSizeNode):
    """VECTOR's sizes: a size whose bytes a parameter gives names a field of a CPUID index and the size it counts
    in. It is made with the base `of` from VECTOR's size declaration."""

    @property
    def references(self) -> Iterator[NodeReference]:
        for size in self.declaration.sizes:
            if isinstance(size.bytes, OperandSizeBytesDeclaration):
                yield NodeReference(size.bytes.field, members=(GenericBitLayoutFieldDeclaration,))
                yield NodeReference(size.bytes.unit, members=(GenericOperandSizeDeclaration,))
