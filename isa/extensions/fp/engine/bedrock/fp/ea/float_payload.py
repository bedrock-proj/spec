from __future__ import annotations

from dataclasses import dataclass

from bedrock.fp.float_format import FloatFormat


@dataclass(frozen=True)
class FloatPayload:
    """A payload holding the exact interchange encoding of a floating-point value. bits is the width of format."""

    bits: int
    format: FloatFormat

    @property
    def signed(self) -> bool:
        """The payload is the encoding of the value itself, so it has no sign to extend."""
        return False
