"""The opcode spaces and the length field that the decoder reads."""

from __future__ import annotations

from dataclasses import dataclass

from bedrock.declaration.error import LoadError
from bedrock.opcode_space import OpcodeSpace


@dataclass(frozen=True)
class Space:
    name: str
    framing_bytes: int
    first_mask: int
    first_value: int
    has_classes: int
    class_bits: int
    low_class: int
    high_class: int
    min_bytes: int


@dataclass(frozen=True)
class LengthField:
    lsb: int
    width: int
    base: int
    invalid: int


@dataclass(frozen=True)
class Spaces:
    spaces: tuple[Space, ...]
    length: LengthField


def spaces(opcode_space: OpcodeSpace) -> Spaces:
    """The spaces of `opcode_space`, each with at most one class range, and its length field."""
    found: list[Space] = []
    for space in opcode_space.spaces:
        classes = space.classes or ()
        if len(classes) > 1:
            raise LoadError(f"{space.path}: the TableGen generator takes one class range per opcode space")
        mask, value = space.first_byte.fixed_mask_and_value()
        found.append(
            Space(
                name=space.identity,
                framing_bytes=space.framing.width,
                first_mask=mask,
                first_value=value,
                has_classes=1 if classes else 0,
                class_bits=opcode_space.class_bits,
                low_class=classes[0].start if classes else 0,
                high_class=classes[0].end if classes else 0,
                min_bytes=space.bytes,
            )
        )
    run = opcode_space.length_run()
    (invalid,) = opcode_space.length.invalid
    return Spaces(tuple(found), LengthField(run.lsb, run.width, opcode_space.length.base, invalid))
