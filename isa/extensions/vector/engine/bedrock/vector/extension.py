"""Engine code of the VECTOR extension: what it adds to the families of the units that depend on it."""

from bedrock.ea.update import UpdateAmount
from bedrock.vector.operand.address import AddressOperand
from bedrock.vector.operand.displacement import DisplacementOperand
from bedrock.vector.width import MaxVlenWidth

MAX_VLEN_PARAMETER = "isa/extensions/VECTOR/cpuid/indices/PARAMETERS#MAX_VLEN_LOG2_QUADWORDS"

CONTRIBUTIONS = (
    MaxVlenWidth("MAX_VLEN", 1, MAX_VLEN_PARAMETER),
    MaxVlenWidth("MAX_VLEN/8", 8, MAX_VLEN_PARAMETER),
    UpdateAmount("vlen_bytes", "VLEN/8", "VLEN/8 bytes, the bytes of the elements of one vector"),
    UpdateAmount("element_count", "element count", "the number of elements of the instruction, before scaling"),
    AddressOperand,
    DisplacementOperand,
)
