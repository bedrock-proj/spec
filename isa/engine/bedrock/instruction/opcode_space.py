from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

from bedrock.bits import BitPattern


class OpcodeSpaceClass(StrEnum):
    """Manual Table 5-2."""

    EXTRASHORT = "extrashort"
    SHORT = "short"
    MEDIUM = "medium"
    LONG = "long"
    EXTRALONG = "extralong"
    XXLONG = "xxlong"


@dataclass(frozen=True)
class _Rule:
    framing: str
    pattern_bits: int
    selector_bits: int
    selector_values: frozenset[int]


# The extended class selector is byte0[1:0] followed by byte1[7:4]; at 63, byte1[3:2] completes an
# eight-bit prefix: 1111110x selects extralong and 11111111 xxlong. 11111110 is reserved for custom extensions.
_RULES = {
    OpcodeSpaceClass.EXTRASHORT: _Rule("0", 7, 0, frozenset()),
    OpcodeSpaceClass.SHORT: _Rule("10", 14, 0, frozenset()),
    OpcodeSpaceClass.MEDIUM: _Rule("11LLLL", 18, 6, frozenset(range(0, 60))),
    OpcodeSpaceClass.LONG: _Rule("11LLLL", 26, 6, frozenset(range(60, 63))),
    OpcodeSpaceClass.EXTRALONG: _Rule("11LLLL", 34, 8, frozenset({0b11111100, 0b11111101})),
    OpcodeSpaceClass.XXLONG: _Rule("11LLLL", 42, 8, frozenset({0b11111111})),
}


def check_encoding(space: OpcodeSpaceClass, encoding: BitPattern) -> None:
    """Check that the bits after the framing fit the length and selector range of the opcode-space class."""
    rule = _RULES[space]
    if encoding.width != rule.pattern_bits:
        raise ValueError(
            f"a {space} encoding has {rule.pattern_bits} bits after the framing ({rule.framing}), not {encoding.width}"
        )
    if rule.selector_bits:
        msb = encoding.width - 1
        values = encoding.values_in(msb, msb - rule.selector_bits + 1)
        outside = sorted(values - rule.selector_values)
        if outside:
            raise ValueError(f"encoding can select class values outside {space}: {outside}")
