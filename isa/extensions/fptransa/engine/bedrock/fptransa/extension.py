"""FPTRANSA extension schema entry module exporting `EXTENSION: ExtensionContract` (D4, D5)."""

from __future__ import annotations

from bedrock.fptransa.accuracy import AccuracyContractMixin, check_accuracy_contracts
from bedrock.instruction import Instruction
from bedrock.specification.extension import ExtensionContract

EXTENSION = ExtensionContract(
    mixins={Instruction: AccuracyContractMixin},
    checks=(check_accuracy_contracts,),
)
