from __future__ import annotations

from typing import Literal, Self

from pydantic import model_validator

from bedrock.ea.form.compact import CompactForm, CompactVariant
from bedrock.fp.ea.float_payload import FloatPayload
from bedrock.fp.float_format import FloatFormat

# The letter of a floating-point immediate's format in its notation: immsf, immdf (manual 6.1.1).
FORMAT_LETTER = {FloatFormat.BINARY32: "s", FloatFormat.BINARY64: "d"}


class FloatImmediateForm(CompactForm[CompactVariant[FloatPayload]]):
    """A floating-point immediate (immsf, immdf). Either format converts to the operation format under FSTATUS.RM."""

    kind: Literal["float_immediate"]

    def notation(self, variant: CompactVariant[FloatPayload]) -> str:
        assert variant.payload is not None
        return f"imm{FORMAT_LETTER[variant.payload.format]}f"

    @model_validator(mode="after")
    def _payload(self) -> Self:
        if any(variant.payload is None for variant in self.variants):
            raise ValueError("every floating-point immediate encoding has a payload")
        return self
