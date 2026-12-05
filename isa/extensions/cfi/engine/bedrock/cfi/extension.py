"""CFI extension schema entry module exporting `EXTENSION: ExtensionContract` (D4, D5)."""

from __future__ import annotations

from bedrock.cfi.landing import LANDING
from bedrock.specification.extension import ExtensionContract, ExtraKind

EXTENSION = ExtensionContract(
    extra_kinds=(ExtraKind(kind=LANDING),),
)
