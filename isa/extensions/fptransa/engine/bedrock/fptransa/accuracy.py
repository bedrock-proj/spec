"""FPTRANSA accuracy contracts (manual 16.10): each approximate transcendental instruction names one contract, whose
ID is an index of the FPTRANSA discovery leaf. The result layout is common to every contract (U-106).
"""

from __future__ import annotations

from typing import Any, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

from bedrock.bits import BitPattern
from bedrock.collection.emits_keys import EmitsKeysMixin, EmittedKey
from bedrock.cpuid.kind import CPUID_INDICES
from bedrock.key.number import Number
from bedrock.key.scope import CollectionScope

# The CPUID result for a contract ID (Figure 16-8). Field names are fixed by the compatibility boundary.
RESULT = BitPattern.parse("P" + "_" * 23 + "R" * 8 + "D" * 16 + "S" * 16)
RESULT_FIELDS = {"P": "PRESENT", "R": "CONTRACT_REVISION", "D": "D_MAX_ULP_Q8_8", "S": "S_MAX_ULP_Q8_8"}
MAX_CONTRACT_ID = 0xFFFF


class AccuracyContract(BaseModel, EmitsKeysMixin):
    """The guarantee an approximate transcendental instruction gives. Its error metric and ISA maximum are common
    to every contract and are stated in the FPTRANSA chapter.
    """

    model_config = ConfigDict(extra="forbid")

    contract_id: int = Field(ge=1, le=MAX_CONTRACT_ID)
    revision: int = Field(ge=0)
    reference: str
    domain: str
    special_values: list[str]
    anchors: list[str]
    properties: list[str]

    @model_validator(mode="after")
    def _revision(self) -> Self:
        width = RESULT.run("R").width
        if self.revision >= 1 << width:
            raise ValueError(f"revision {self.revision} does not fit {RESULT_FIELDS['R']} ({width} bits)")
        return self

    def emitted_keys(self, context: Any, parent: Any, where: str) -> list[EmittedKey]:
        """The contract ID is an index of the owning extension's discovery leaf."""
        indices = f"{context.registry.origin(parent.path)}/{CPUID_INDICES.name}"
        key: Number[Any, CollectionScope] = Number(self.contract_id, self.contract_id)
        return [EmittedKey(CollectionScope, indices, key, f"{parent.path} accuracy contract")]
