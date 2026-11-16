"""Engine code of the VECTOR extension: what it adds to the families of the units that depend on it."""

from bedrock.vector.operand.address import AddressOperand
from bedrock.vector.operand.displacement import DisplacementOperand
from bedrock.vector.width import VlenWidth

CONTRIBUTIONS = (
    VlenWidth("VLEN", 1),
    VlenWidth("VLEN/8", 8),
    AddressOperand,
    DisplacementOperand,
)
