"""FPTRANSA accuracy contracts (manual 16.10): each approximate transcendental instruction names one contract, whose
ID is an index of the FPTRANSA discovery leaf. The result layout is common to every contract (U-106).
"""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from bedrock.collection.emits_keys import EmitsKeysMixin, EmittedKey
from bedrock.cpuid.fixed_field import FixedField
from bedrock.cpuid.kind import CPUID_INDICES
from bedrock.key.number import Number
from bedrock.key.scope import CollectionScope

# The CPUID result for a contract ID (Figure 16-8). Field names are fixed by the compatibility boundary.
RESULT = (
    FixedField("PRESENT", 63, 63, "The instruction and both its S and D encodings are available under this contract."),
    FixedField("D_MAX_ULP_Q8_8", 31, 16, "Certified worst-case D-format ULP bound, rounded upward to unsigned Q8.8."),
    FixedField("S_MAX_ULP_Q8_8", 15, 0, "Certified worst-case S-format ULP bound, rounded upward to unsigned Q8.8."),
)
MAX_CONTRACT_ID = 0xFFFF


class AccuracyContract(BaseModel, EmitsKeysMixin):
    """The guarantee an approximate transcendental instruction gives. Its error metric and ISA maximum are common
    to every contract and are stated in the FPTRANSA chapter.
    """

    model_config = ConfigDict(extra="forbid")

    contract_id: int = Field(ge=1, le=MAX_CONTRACT_ID)
    reference: str
    domain: str
    special_values: list[str]
    anchors: list[str]
    properties: list[str]

    def emitted_keys(self, context: Any, parent: Any, where: str) -> list[EmittedKey]:
        """The contract ID is an index of the owning extension's discovery leaf."""
        indices = f"{context.registry.origin(parent.path)}/{CPUID_INDICES.name}"
        key: Number[Any, CollectionScope] = Number(self.contract_id, self.contract_id)
        return [EmittedKey(CollectionScope, indices, key, f"{parent.path} accuracy contract")]
