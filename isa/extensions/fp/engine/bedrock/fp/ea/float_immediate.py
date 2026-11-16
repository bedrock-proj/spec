from __future__ import annotations

from typing import Literal, Self

from pydantic import model_validator

from bedrock.ea.form.compact import CompactForm, CompactVariant
from bedrock.fp.ea.float_payload import FloatPayload


class FloatImmediateForm(CompactForm[CompactVariant[FloatPayload]]):
    """A floating-point immediate (immsf, immdf). Either format converts to the operation format under FSTATUS.RM."""

    kind: Literal["float_immediate"]

    @model_validator(mode="after")
    def _payload(self) -> Self:
        if any(variant.payload is None for variant in self.variants):
            raise ValueError("every floating-point immediate encoding has a payload")
        return self
