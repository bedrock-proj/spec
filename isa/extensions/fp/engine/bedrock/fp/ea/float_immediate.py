from __future__ import annotations

from typing import ClassVar, Literal, Self

from pydantic import model_validator

from bedrock.ea.form.compact import CompactForm, CompactVariant
from bedrock.errors import LoadError
from bedrock.fp.ea.float_payload import FloatPayload
from bedrock.fp.float_format import FloatFormat
from bedrock.size import Size
from bedrock.statement.line import Hole, ToEa
from bedrock.statement.spelled import EaEncoding, EaWriting, Spelled
from bedrock.statement.value import FloatClass, Floats

# The letter of a floating-point immediate's format in its notation: immsf, immdf (manual 6.1.1).
FORMAT_LETTER = {FloatFormat.BINARY32: "s", FloatFormat.BINARY64: "d"}


class FloatImmediateForm(CompactForm[CompactVariant, FloatPayload]):
    """A floating-point immediate (immsf, immdf). The format of the size that the size field selects is the format of
    the payload. Either format converts to the operation format under FSTATUS.RM.
    """

    YIELDS_VALUE: ClassVar[bool] = True

    kind: Literal["float_immediate"]

    def payload(self, size: Size) -> FloatPayload:
        # FP adds format to Size (extension.py), so a size of a unit that FP does not reach has none.
        chosen: FloatFormat | None = getattr(size, "format", None)
        if chosen is None:
            raise LoadError(f"{self.path}: size {size.path} has no floating-point format")
        return FloatPayload(chosen.bits, chosen)

    def payload_name(self, payload: FloatPayload) -> str:
        return f"imm{FORMAT_LETTER[payload.format]}f"

    def size_name(self, letter: str) -> str:
        return f"imm({letter})f"

    def notation(self, variant: CompactVariant, payload: str | None) -> str:
        assert payload is not None
        return payload

    def spelled(self, writing: EaWriting) -> list[Spelled]:
        """A floating-point value in the format of the operand's width. A payload takes the values that its format
        holds exactly; the narrowest format that holds a value is its class.
        """
        if not isinstance(writing.width, int):
            raise LoadError(f"{writing.owner} has no fixed width for an immediate of {self.path}")
        formats = [found for found in FloatFormat if found.bits <= writing.width]
        found: list[Spelled] = []
        for encoding in self.encodings():
            payload = encoding.payload
            assert payload is not None
            classes = frozenset(_class(format_) for format_ in formats if format_.bits <= payload.bits)
            owner = writing.owner
            chosen = EaEncoding(
                owner, self.name, encoding.pattern, payload=payload.bits, payload_name=self.payload_name(payload)
            )
            found.append(Spelled((Hole(Floats(classes), (owner,), into=ToEa(owner)),), chosen))
        return found

    @model_validator(mode="after")
    def _payload(self) -> Self:
        if not self.every_variant_sized():
            raise ValueError("every floating-point immediate encoding has the size field")
        return self


def _class(format_: FloatFormat) -> FloatClass:
    """The values that format_ holds exactly and no narrower format does; 1 + 2^-t (t the trailing significand bits)
    is one of them.
    """
    return FloatClass(format_.bits, float.hex(1 + 2.0**-format_.trailing_significand_bits))
