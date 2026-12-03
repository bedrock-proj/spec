"""FP's part of the assembler: how a line writes an EA operand in a floating-point immediate form."""

from __future__ import annotations

from bedrock.errors import LoadError
from bedrock.fp.ea.float_immediate import FloatImmediateForm
from bedrock.fp.float_format import FloatFormat
from bedrock.statement.ea import spelled
from bedrock.statement.line import Hole, ToEa
from bedrock.statement.spelled import EaEncoding, EaWriting, Spelled
from bedrock.statement.value import FloatClass, Floats


@spelled.register
def _float_immediate(form: FloatImmediateForm, writing: EaWriting) -> list[Spelled]:
    """A floating-point value in the format of the operand's width. A payload takes the values that its format holds
    exactly; the narrowest format that holds a value is its class.
    """
    if not isinstance(writing.width, int):
        raise LoadError(f"{writing.owner} has no fixed width for an immediate of {form.path}")
    formats = [found for found in FloatFormat if found.bits <= writing.width]
    found: list[Spelled] = []
    owner = writing.owner
    for encoding in form.encodings():
        payload = encoding.payload
        assert payload is not None
        classes = frozenset(_class(format_) for format_ in formats if format_.bits <= payload.bits)
        chosen = EaEncoding(
            owner, form.name, encoding.pattern, payload=payload.bits, payload_name=form.payload_name(payload)
        )
        found.append(Spelled((Hole(Floats(classes), (owner,), into=ToEa(owner)),), chosen))
    return found


def _class(format_: FloatFormat) -> FloatClass:
    """The values that format_ holds exactly and no narrower format does; 1 + 2^-t (t the trailing significand bits)
    is one of them.
    """
    return FloatClass(format_.bits, float.hex(1 + 2.0**-format_.trailing_significand_bits))
