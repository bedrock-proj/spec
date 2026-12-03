from __future__ import annotations

from dataclasses import dataclass, field

from bedrock.fp.float_format import FloatFormat
from bedrock.size import Size


@dataclass(frozen=True)
class FloatPayload:
    """A payload holding the exact interchange encoding of a floating-point value. bits is the width of format; size
    is the size whose format it is, which the size field selects.
    """

    bits: int
    format: FloatFormat
    size: Size = field(compare=False)

    @property
    def signed(self) -> bool:
        """The payload is the encoding of the value itself, so it has no sign to extend."""
        return False
