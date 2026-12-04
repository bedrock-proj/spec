"""Engine code of the VECTOR extension: what it adds to the families of the units that depend on it."""

from bedrock.ea.update import UpdateAmount
from bedrock.vector.max_vlen import MAX_VLEN
from bedrock.vector.operand.address import AddressOperand
from bedrock.vector.operand.displacement import DisplacementOperand
from bedrock.vector.width import MaxVlenWidth

CONTRIBUTIONS = (
    MAX_VLEN,
    MaxVlenWidth("MAX_VLEN", 1),
    MaxVlenWidth("MAX_VLEN/8", 8),
    UpdateAmount("vlen_bytes", "VLEN/8", "VLEN/8 bytes, the bytes of the elements of one vector"),
    UpdateAmount("element_count", "element count", "the number of elements of the instruction, before scaling"),
    AddressOperand,
    DisplacementOperand,
)
