"""Bit diagrams (style/bedrock-reference/bit-diagram.sty): a bit string byte by byte, each byte as runs of fixed bits
and of field letters.
"""

from __future__ import annotations

from dataclasses import dataclass

from bedrock.bits import BYTE

# Bit-diagram metrics: a bit cell and a 7pt Courier character, in pt.
BIT_CELL = 0.0715625 * 72
CHARACTER = 4.2
ROW_BYTES = 8


@dataclass(frozen=True)
class Segment:
    """Bits of one byte that show one label: fixed bits show their values."""

    label: str
    width: int
    fixed: bool


def byte_strings(bits: str) -> list[str]:
    """The bit string split into its bytes, from bit 7 of its first byte."""
    if len(bits) % BYTE:
        raise ValueError(f"bit string of {len(bits)} bits is not whole bytes")
    return [bits[start : start + BYTE] for start in range(0, len(bits), BYTE)]


def diagram_bytes(bits: str, abbreviations: list[tuple[str, str]]) -> list[list[Segment]]:
    """The bit string from bit 7 of its first byte, byte by byte. A label too wide for its bits joins abbreviations."""
    return [_segments(byte, abbreviations) for byte in byte_strings(bits)]


def diagram_field(bits: str, abbreviations: list[tuple[str, str]]) -> list[Segment]:
    """A field of any width, as one run of segments numbered from its msb down to 0."""
    return _segments(bits, abbreviations)


def diagram_rows(bits: str, abbreviations: list[tuple[str, str]]) -> list[tuple[int, list[list[Segment]]]]:
    """The bit string in rows of at most ROW_BYTES bytes: (first byte, bytes)."""
    byte_list = diagram_bytes(bits, abbreviations)
    return [(start, byte_list[start : start + ROW_BYTES]) for start in range(0, len(byte_list), ROW_BYTES)]


def _segments(byte: str, abbreviations: list[tuple[str, str]]) -> list[Segment]:
    segments: list[Segment] = []
    for char in byte:
        fixed = char in "01"
        last = segments[-1] if segments else None
        if last is not None and last.fixed == fixed and (fixed or last.label == char):
            segments[-1] = Segment(last.label + char if fixed else last.label, last.width + 1, fixed)
        else:
            segments.append(Segment(char, 1, fixed))
    return [_fitted(segment, abbreviations) for segment in segments]


def _fitted(segment: Segment, abbreviations: list[tuple[str, str]]) -> Segment:
    """A label too wide for its bits becomes p1, p2, ...; the entry lists what each stands for."""
    if segment.fixed or len(segment.label) * CHARACTER + 0.5 <= segment.width * BIT_CELL:
        return segment
    known = {name: short for short, name in abbreviations}
    if segment.label not in known:
        known[segment.label] = f"p{len(abbreviations) + 1}"
        abbreviations.append((known[segment.label], segment.label))
    return Segment(known[segment.label], segment.width, False)
