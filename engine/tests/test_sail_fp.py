"""The Sail model of the FP and FPTRANSA instructions: operands, conversions and results of the FP chapters."""

from __future__ import annotations

from typing import Any

import pytest

FP_STATE = """
          FSTATUS = Mk_FSTATUS_value(0x0000);
          FFLAGS = Mk_FFLAGS_value(0x0000);
          FP_STATE_MODIFIED = 0b0;
"""

# The compact values of the FEA immediates: immsf and immdf.
IMMSF = "0b1011110"
IMMDF = "0b1011111"


def _float_immediate(size: int, compact: str, payload: str, f1: str, fstatus: str = "0x0000") -> str:
    """A scenario that executes FADD.<size> #payload, F1 and gives the event or SINGLE_STEP, F1 and FFLAGS."""
    return f"""
        val scenario : unit -> (event, bits(64), bits(16))
        function scenario() = {{
          {FP_STATE}
          FSTATUS = Mk_FSTATUS_value({fstatus});
          F1 = {f1};
          let src = FEA_decode({compact}, sail_zeros(16), {payload});
          let raised : event = try {{
            execute(FADD_FORM1(struct {{size = {size}, src = src, dst = ref F1}}));
            SINGLE_STEP
          }} catch {{ Event(found) => found }};
          (raised, F1, FFLAGS.bits)
        }}
    """


@pytest.mark.parametrize(
    ("size", "compact", "payload", "f1", "fstatus", "expected"),
    [
        # FEA Profile: the immdf 1.5 converts exactly to S; 1.0 + 1.5 is 2.5.
        (32, IMMDF, "0x3FF8000000000000", "0x000000003F800000", "0x0000", "(SINGLE_STEP, 0x0000000040200000, 0x0000)"),
        # The immsf 1.5 converts exactly to D.
        (64, IMMSF, "0x000000003FC00000", "0x3FF0000000000000", "0x0000", "(SINGLE_STEP, 0x4004000000000000, 0x0000)"),
        # The immdf 0.1 rounds to the S value 0x3DCCCCCD: the NX of the conversion joins the causes of the addition.
        (32, IMMDF, "0x3FB999999999999A", "0x0000000000000000", "0x0000", "(SINGLE_STEP, 0x000000003DCCCCCD, 0x0001)"),
        # With NX_EN 1, the NX of the conversion raises FLOATING_POINT_EXCEPTION, and F1 and FFLAGS keep their values.
        (
            32,
            IMMDF,
            "0x3FB999999999999A",
            "0x0000000000000000",
            "0x0001",
            "(FLOATING_POINT_EXCEPTION, 0x0000000000000000, 0x0000)",
        ),
        # The signaling NaN immsf 0x7F800001 converts to the quiet D NaN with its payload at the top of T, and generates
        # NV. The addition then gives that NaN.
        (64, IMMSF, "0x000000007F800001", "0x3FF0000000000000", "0x0000", "(SINGLE_STEP, 0x7FF8000020000000, 0x0010)"),
    ],
)
def test_an_fea_immediate_converts_to_the_operation_format(
    make_tree: Any, size: int, compact: str, payload: str, f1: str, fstatus: str, expected: str
) -> None:
    tree = make_tree(["fadd"])
    assert tree.evaluate(_float_immediate(size, compact, payload, f1, fstatus), "scenario()") == expected
