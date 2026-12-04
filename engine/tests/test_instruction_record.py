"""The record of an encoded instruction (Encoding chapter): the parts after the opcode space in Payload Order."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from conftest import Tree

# Two EA operands and a payload of the form, in an opcode space of 4 bytes.
PROBE = """\
description: test
privilege: unprivileged
flags: {write: {Z: unchanged, N: unchanged, C: unchanged, V: unchanged}}
forms:
  - opcode_space: isa/OPCODE_SPACE#LONG
    variants:
      - {encoding: "1111000000zzsssssssddddddd", bits: {count: 16}}
    fields:
      z: {name: size, kind: size, table: isa/SIZE#SIZE_BWLQ}
      s: {name: first, kind: ea, profile: isa/EA, role: value, width: size}
      d: {name: second, kind: ea, profile: isa/EA, role: value, width: size}
    payload:
      count: {kind: immediate, signed: true, width: size}
    syntax_order: [first, second, count]
"""


@dataclass(frozen=True)
class Parts:
    """What an EA encoding appends: a descriptor and a payload of these widths."""

    descriptor_bits: int
    payload_bits: int
    payload_name: str | None = None
    relative: bool = False


def test_payloads_follow_the_three_groups_of_payload_order(make_tree: Callable[..., Tree]) -> None:
    tree = make_tree()
    tree.instruction("probe", PROBE)
    form = tree.load().registry.get("isa/instructions/PROBE").forms[0]
    layout = form.record(form.variants[0]).layout({"first": Parts(16, 32), "second": Parts(24, 8)})
    # Payload Order section: each extended descriptor, then each other payload that an EA operand selects, then each
    # payload that is not part of an EA operand; in each group in the order of the operands. Byte 4 follows the
    # opcode space.
    assert [(part.operand, part.descriptor, part.site.byte_offset(), part.site.bits) for part in layout.parts] == [
        ("first", True, 4, 16),
        ("second", True, 6, 24),
        ("first", False, 9, 32),
        ("second", False, 13, 8),
        ("count", False, 14, 16),
    ]
    assert layout.length == 16
