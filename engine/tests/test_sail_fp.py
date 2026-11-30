"""The Sail model of the FP and FPTRANSA instructions: operands, conversions and results of the FP chapters."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
from sail_scenarios import reference_of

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


def _register_form(form: int, size: int, source: str, before: str, read: str) -> str:
    """A scenario that executes FCVTS form form of size from R1 or F1 to F2 or R2 and gives the event or
    SINGLE_STEP, the destination and FFLAGS.
    """
    return f"""
        val scenario : unit -> (event, bits(64), bits(16))
        function scenario() = {{
          {FP_STATE}
          R1 = {source};
          F1 = {source};
          R2 = {before};
          F2 = {before};
          let operands : FCVTS_FORM{form}_operands =
            struct {{size = {size}, src = ref {"R1" if form == 3 else "F1"}, dst = ref {read}}};
          let raised : event = try {{ execute(FCVTS_FORM{form}(operands)); SINGLE_STEP }} catch {{
            Event(found) => found
          }};
          (raised, {read}, FFLAGS.bits)
        }}
    """


@pytest.mark.parametrize(
    ("form", "size", "source", "read", "expected"),
    [
        # Floating-Point Conversions: a conversion to an integer truncates toward zero and writes a signed result to a
        # general register sign-extended. 3.75 gives 3 and -3.75 gives -3; both generate NX.
        (2, 32, "0x0000000040700000", "R2", "(SINGLE_STEP, 0x0000000000000003, 0x0001)"),
        (2, 32, "0x00000000C0700000", "R2", "(SINGLE_STEP, 0xFFFFFFFFFFFFFFFD, 0x0001)"),
        # 3e10 is greater than the range of L: the greatest L value and NV. In Q it is the exact integer 30000001024.
        (2, 32, "0x0000000050DF8476", "R2", "(SINGLE_STEP, 0x000000007FFFFFFF, 0x0010)"),
        (2, 64, "0x0000000050DF8476", "R2", "(SINGLE_STEP, 0x00000006FC23B000, 0x0000)"),
        # 200 is greater than the range of B; a NaN gives 0. Both generate NV.
        (2, 8, "0x0000000043480000", "R2", "(SINGLE_STEP, 0x000000000000007F, 0x0010)"),
        (2, 32, "0x000000007FC00000", "R2", "(SINGLE_STEP, 0x0000000000000000, 0x0010)"),
        # A conversion from an integer reads its low bits and rounds: 2^24 + 1 rounds to 2^24 in S and generates NX,
        # and the W integer 0xFFFF is -1.
        (3, 32, "0x0000000001000001", "F2", "(SINGLE_STEP, 0x000000004B800000, 0x0001)"),
        (3, 16, "0x000000000000FFFF", "F2", "(SINGLE_STEP, 0x00000000BF800000, 0x0000)"),
        # The H source 1.0 converts exactly to S; the D source 0.1 rounds to 0x3DCCCCCD and generates NX.
        (0, 16, "0x0000000000003C00", "F2", "(SINGLE_STEP, 0x000000003F800000, 0x0000)"),
        (1, 64, "0x3FB999999999999A", "F2", "(SINGLE_STEP, 0x000000003DCCCCCD, 0x0001)"),
    ],
)
def test_fcvts_converts_between_s_and_the_suffix_representation(
    make_tree: Any, form: int, size: int, source: str, read: str, expected: str
) -> None:
    tree = make_tree(["fcvts"])
    scenario = _register_form(form, size, source, "0x0000000000000000", read)
    assert tree.evaluate(scenario, "scenario()") == expected


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        # S 1.0 is H 0x3C00.
        ("0x000000003F800000", "(SINGLE_STEP, 0x3C00, 0x0000)"),
        # S 65520 rounds above the largest H value in NEAREST_EVEN: +infinity, OF and NX.
        ("0x00000000477FF000", "(SINGLE_STEP, 0x7C00, 0x0005)"),
    ],
)
def test_fcvts_to_h_writes_the_bytes_of_h_to_memory(make_tree: Any, source: str, expected: str) -> None:
    tree = make_tree(["fcvts"])
    scenario = f"""
        val scenario : unit -> (event, bits(16), bits(16))
        function scenario() = {{
          {FP_STATE}
          pabits = 40;
          PTCR = Mk_PTCR_value(sail_zeros(64));
          DS = Mk_SEGMENT_value(0x0000000000003FFE);
          F1 = {source};
          let raised : event = try {{
            FCVTS_TO_FLOAT(16, FLOAT(ref F1), Memory(struct {{segment = ref DS, offset = 0x0000000000002000}}));
            SINGLE_STEP
          }} catch {{ Event(found) => found }};
          (raised, emulator_read(64, 0x0000000000002000, 2), FFLAGS.bits)
        }}
    """
    assert tree.evaluate(scenario, "scenario()") == expected


def test_the_operation_of_fcvts_shows_each_function_that_its_forms_call(make_tree: Any, tmp_path: Path) -> None:
    # U-245: the forms of FCVTS name their functions, and the Operation shows each in form order.
    tree = make_tree(["fcvts"])
    operation = reference_of(tree, tmp_path).operations["isa/extensions/FP/instructions/FCVTS"]
    headers = [line for line in operation.body.split("\n") if line.startswith("function ")]
    assert headers == [
        "function FCVTS_FROM_FLOAT(size, src, dst) = {",
        "function FCVTS_TO_INTEGER(size, src, dst) = {",
        "function FCVTS_FROM_INTEGER(size, src, dst) = {",
        "function FCVTS_TO_FLOAT(size, src, dst) = {",
    ]
    assert all(operation.body[use.start : use.end] == use.name for use in operation.uses)

