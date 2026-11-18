"""Engine code of the VECTOR extension: what it adds to the families of the units that depend on it."""

from bedrock.ea.update import UpdateAmount
from bedrock.vector.operand.address import AddressOperand
from bedrock.vector.operand.displacement import DisplacementOperand
from bedrock.vector.width import VlenWidth

CONTRIBUTIONS = (
    VlenWidth("VLEN", 1),
    VlenWidth("VLEN/8", 8),
    UpdateAmount("vlen_bytes", "VLEN/8", "VLEN/8 bytes, the length of one vector register"),
    UpdateAmount("element_count", "element count", "the number of elements of the instruction, before scaling"),
    AddressOperand,
    DisplacementOperand,
)
