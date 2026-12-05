"""VECTOR extension schema entry module exporting `EXTENSION: ExtensionContract` (D4, D5)."""

from __future__ import annotations

from bedrock.specification.extension import ExtensionContract, ExtraKind
from bedrock.vector.ea.update.elements import ElementsUpdate
from bedrock.vector.ea.update.length import LengthUpdate
from bedrock.vector.instruction.operand.address import AddressOperand
from bedrock.vector.instruction.operand.displacement import DisplacementOperand
from bedrock.vector.max_vlen import MAX_VLEN
from bedrock.vector.register.width import WIDTH_RULES

EXTENSION = ExtensionContract(
    operand_kinds={"displacement": DisplacementOperand},
    fixed_kinds={"address": AddressOperand},
    ea_update_rules={
        "vlen_bytes": LengthUpdate(),
        "element_count": ElementsUpdate(),
    },
    width_rules=WIDTH_RULES,
    extra_kinds=(ExtraKind(kind=MAX_VLEN),),
)
