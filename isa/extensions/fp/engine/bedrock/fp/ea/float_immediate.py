from __future__ import annotations

from typing import Literal, Self

from pydantic import model_validator

from bedrock.ea.form.compact import CompactForm, CompactVariant
from bedrock.errors import LoadError
from bedrock.fp.ea.float_payload import FloatPayload
from bedrock.fp.float_format import FloatFormat
from bedrock.size import Size

# The letter of a floating-point immediate's format in its notation: immsf, immdf (manual 6.1.1).
FORMAT_LETTER = {FloatFormat.BINARY32: "s", FloatFormat.BINARY64: "d"}


class FloatImmediateForm(CompactForm[CompactVariant, FloatPayload]):
    """A floating-point immediate (immsf, immdf). The format of the size that the size field selects is the format of
    the payload. Either format converts to the operation format under FSTATUS.RM.
    """

    kind: Literal["float_immediate"]

    def payload(self, size: Size) -> FloatPayload:
        # FP adds format to Size (extension.py), so a size of a unit that FP does not reach has none.
        chosen: FloatFormat | None = getattr(size, "format", None)
        if chosen is None:
            raise LoadError(f"{self.path}: size {size.path} has no floating-point format")
        if chosen.bits != size.bytes * 8:
            raise LoadError(f"{self.path}: size {size.path} is {size.bytes * 8} bits, but {chosen} is {chosen.bits}")
        return FloatPayload(chosen.bits, chosen)

    def payload_name(self, payload: FloatPayload) -> str:
        return f"imm{FORMAT_LETTER[payload.format]}f"

    def size_name(self, letter: str) -> str:
        return f"imm({letter})f"

    def notation(self, variant: CompactVariant, payload: str | None) -> str:
        assert payload is not None
        return payload

    @model_validator(mode="after")
    def _payload(self) -> Self:
        if not self.every_variant_sized():
            raise ValueError("every floating-point immediate encoding has the size field")
        return self
