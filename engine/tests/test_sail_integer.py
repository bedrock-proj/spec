"""The Sail bodies of the base integer instructions: the results, events and FLAGS that their descriptions give.

FLAGS.bits holds V in bit 0, C in bit 1, N in bit 2 and Z in bit 3.
"""

from __future__ import annotations

from typing import Any

import pytest


@pytest.mark.parametrize(
    ("expression", "expected"),
    [
        # 0xF0 AND 0x8F = 0x80: Z 0, N 1, and C and V 0.
        ("integer_and(0xF0, 0x8F)", "(0x80, 0b0, 0b1, 0b0, 0b0)"),
        # 0xF0 AND 0x0F = 0: Z 1.
        ("integer_and(0xF0, 0x0F)", "(0x00, 0b1, 0b0, 0b0, 0b0)"),
    ],
)
def test_integer_and_gives_the_conjunction_with_z_and_n_and_clears_c_and_v(
    make_tree: Any, expression: str, expected: str
) -> None:
    tree = make_tree(["add"])
    scenario = f"""
        val scenario : unit -> (bits(8), bits(1), bits(1), bits(1), bits(1))
        function scenario() = {{
          let result = {expression};
          (result.value, result.Z, result.N, result.C, result.V)
        }}
    """
    assert tree.evaluate(scenario, "scenario()") == expected
