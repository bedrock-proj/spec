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


def _execute(clause: str, fields: str, setup: str, result: str) -> str:
    """A scenario that makes setup, executes the form clause with the operand fields and gives the event or
    SINGLE_STEP, result and FFLAGS.
    """
    return f"""
        val scenario : unit -> (event, bits(64), bits(16))
        function scenario() = {{
          {FP_STATE}
          {setup}
          let operands : {clause}_operands = struct {{{fields}}};
          let raised : event = try {{ execute({clause}(operands)); SINGLE_STEP }} catch {{ Event(found) => found }};
          (raised, {result}, FFLAGS.bits)
        }}
    """


@pytest.mark.parametrize(
    ("lhs", "rhs", "fstatus", "expected"),
    [
        # Flags of a Floating-Point Relation: less sets N and C, greater clears all four.
        ("0x3F800000", "0x40000000", "0x0000", "(SINGLE_STEP, 0x0000000000000006, 0x0000)"),
        ("0x40000000", "0x3F800000", "0x0000", "(SINGLE_STEP, 0x0000000000000000, 0x0000)"),
        # -0 and +0 have the same numeric value: equal sets Z.
        ("0x80000000", "0x00000000", "0x0000", "(SINGLE_STEP, 0x0000000000000008, 0x0000)"),
        # Negative infinity is less than every finite value.
        ("0xFF800000", "0xBF800000", "0x0000", "(SINGLE_STEP, 0x0000000000000006, 0x0000)"),
        # A NaN operand makes the relation unordered, which sets V. Only a signaling NaN generates NV.
        ("0x7FC00000", "0x3F800000", "0x0000", "(SINGLE_STEP, 0x0000000000000001, 0x0000)"),
        ("0x7F800001", "0x3F800000", "0x0000", "(SINGLE_STEP, 0x0000000000000001, 0x0010)"),
        # With NV_EN 1, NV raises FLOATING_POINT_EXCEPTION, and FLAGS and FFLAGS keep their values.
        ("0x7F800001", "0x3F800000", "0x0010", "(FLOATING_POINT_EXCEPTION, 0x000000000000000F, 0x0000)"),
    ],
)
def test_fcmp_writes_the_flags_of_the_relation_of_lhs_to_rhs(
    make_tree: Any, lhs: str, rhs: str, fstatus: str, expected: str
) -> None:
    tree = make_tree(["fcmp"])
    setup = f"FSTATUS = Mk_FSTATUS_value({fstatus}); FLAGS = Mk_FLAGS_value(0x000F); F1 = 0x00000000{rhs[2:]};"
    setup += f" F2 = 0x00000000{lhs[2:]};"
    flags = "sail_zero_extend(FLAGS.bits, 64)"
    scenario = _execute("FCMP_FORM0", "size = 32, rhs = ref F1, lhs = ref F2", setup, flags)
    assert tree.evaluate(scenario, "scenario()") == expected


@pytest.mark.parametrize(
    ("dst", "src", "expected"),
    [
        # FMIN selects the lesser numeric operand.
        ("0x40000000", "0x3F800000", "(SINGLE_STEP, 0x000000003F800000, 0x0000)"),
        # When exactly one operand is a NaN, FMIN selects the numeric operand; a signaling NaN generates NV.
        ("0x7FC00000", "0x3F800000", "(SINGLE_STEP, 0x000000003F800000, 0x0000)"),
        ("0x7F800001", "0x3F800000", "(SINGLE_STEP, 0x000000003F800000, 0x0010)"),
        # Of positive zero and negative zero, FMIN selects negative zero.
        ("0x00000000", "0x80000000", "(SINGLE_STEP, 0x0000000080000000, 0x0000)"),
        # When both are NaNs, the NaN Results rules select dst, the first in operand order, quieted.
        ("0x7FC00001", "0x7FC00002", "(SINGLE_STEP, 0x000000007FC00001, 0x0000)"),
        ("0x7F800002", "0x7FC00003", "(SINGLE_STEP, 0x000000007FC00002, 0x0010)"),
    ],
)
def test_fmin_selects_the_lesser_numeric_operand(make_tree: Any, dst: str, src: str, expected: str) -> None:
    tree = make_tree(["fmin"])
    setup = f"F1 = 0x00000000{src[2:]}; F2 = 0x00000000{dst[2:]};"
    scenario = _execute("FMIN_FORM0", "size = 32, src = ref F1, dst = ref F2", setup, "F2")
    assert tree.evaluate(scenario, "scenario()") == expected


@pytest.mark.parametrize(
    ("src", "fstatus", "expected"),
    [
        # FINT rounds in the direction of FSTATUS.RM and generates NX when the result is not equal to src.
        ("0x40200000", "0x0000", "(SINGLE_STEP, 0x0000000040000000, 0x0001)"),
        ("0x40600000", "0x0000", "(SINGLE_STEP, 0x0000000040800000, 0x0001)"),
        ("0x40066666", "0x0060", "(SINGLE_STEP, 0x0000000040400000, 0x0001)"),
        # An integral source gives itself without NX.
        ("0x40400000", "0x0000", "(SINGLE_STEP, 0x0000000040400000, 0x0000)"),
        # -0.3 rounds to a zero of its sign.
        ("0xBE99999A", "0x0000", "(SINGLE_STEP, 0x0000000080000000, 0x0001)"),
        # A signaling NaN gives itself quieted and NV; an infinity gives itself.
        ("0x7F800001", "0x0000", "(SINGLE_STEP, 0x000000007FC00001, 0x0010)"),
        ("0xFF800000", "0x0000", "(SINGLE_STEP, 0x00000000FF800000, 0x0000)"),
    ],
)
def test_fint_rounds_to_an_integral_value(make_tree: Any, src: str, fstatus: str, expected: str) -> None:
    tree = make_tree(["fint"])
    setup = f"FSTATUS = Mk_FSTATUS_value({fstatus}); F1 = 0x00000000{src[2:]}; F2 = sail_zeros(64);"
    scenario = _execute("FINT_FORM1", "size = 32, src = ref F1, dst = ref F2", setup, "F2")
    assert tree.evaluate(scenario, "scenario()") == expected


@pytest.mark.parametrize(
    ("src", "expected"),
    [
        ("0xBFC00000", "(SINGLE_STEP, 0x000000003FC00000, 0x0000)"),
        # FABS defines its result bit by bit: a signaling NaN keeps its kind and generates no cause.
        ("0xFF800001", "(SINGLE_STEP, 0x000000007F800001, 0x0000)"),
    ],
)
def test_fabs_clears_the_sign_of_src(make_tree: Any, src: str, expected: str) -> None:
    tree = make_tree(["fabs"])
    setup = f"F1 = 0x00000000{src[2:]}; F2 = sail_zeros(64);"
    scenario = _execute("FABS_FORM0", "size = 32, src = ref F1, dst = ref F2", setup, "F2")
    assert tree.evaluate(scenario, "scenario()") == expected


def test_fabs_commits_the_causes_of_the_conversion_of_an_fea_immediate(make_tree: Any) -> None:
    # FABS cause NV: the conversion of the immsf signaling NaN 0x7F800001 to D generates NV.
    tree = make_tree(["fabs"])
    setup = f"F2 = sail_zeros(64); let src = FEA_decode({IMMSF}, sail_zeros(16), 0x000000007F800001);"
    scenario = _execute("FABS_FORM1", "size = 64, src = src, dst = ref F2", setup, "F2")
    assert tree.evaluate(scenario, "scenario()") == "(SINGLE_STEP, 0x7FF8000020000000, 0x0010)"


@pytest.mark.parametrize(
    ("src", "fstatus", "expected"),
    [
        # implementation-defined-values: an infinity or a magnitude above pi/4 gives the default NaN and NV without
        # the implementation's result (the scenario gives none, so a use of it would stop the model).
        ("0x7F800000", "0x0000", "(SINGLE_STEP, 0x000000007FC00000, 0x0010)"),
        ("0x3F4CCCCD", "0x0000", "(SINGLE_STEP, 0x000000007FC00000, 0x0010)"),
        # A zero source gives itself.
        ("0x80000000", "0x0000", "(SINGLE_STEP, 0x0000000080000000, 0x0000)"),
        # A signaling NaN gives itself quieted and NV.
        ("0x7F800001", "0x0000", "(SINGLE_STEP, 0x000000007FC00001, 0x0010)"),
    ],
)
def test_fsina_gives_the_special_values_of_its_contract(make_tree: Any, src: str, fstatus: str, expected: str) -> None:
    tree = make_tree(["fsina"])
    assert tree.evaluate(_fsina(src, fstatus, "[||]"), "scenario()") == expected


@pytest.mark.parametrize(
    ("src", "result", "fstatus", "expected"),
    [
        # Inside the domain, the result is the implementation's: 0x3EF57745 is 1 ULP from sin(0.5) = 0x3EF57744.
        # It is not the exact value of sin(0.5), so NX.
        ("0x3F000000", "0x3EF57745", "0x0000", "(SINGLE_STEP, 0x000000003EF57745, 0x0001)"),
        # With FSTATUS.FTZ 1, a tiny result becomes a zero of its sign and generates UF and NX.
        ("0x00080000", "0x00080000", "0x0080", "(SINGLE_STEP, 0x0000000000000000, 0x0003)"),
    ],
)
def test_fsina_writes_the_result_of_the_implementation_inside_the_domain(
    make_tree: Any, src: str, result: str, fstatus: str, expected: str
) -> None:
    tree = make_tree(["fsina"])
    results = f"[|(1, 0x00000000{result[2:]})|]"
    assert tree.evaluate(_fsina(src, fstatus, results), "scenario()") == expected


def _fsina(src: str, fstatus: str, results: str) -> str:
    """A scenario that executes FSINA.S F1, F2 with the implementation's results and gives the event or SINGLE_STEP,
    F2 and FFLAGS.
    """
    return f"""
        val scenario : unit -> (event, bits(64), bits(16))
        function scenario() = {{
          {FP_STATE}
          FSTATUS = Mk_FSTATUS_value({fstatus});
          fptransa_results = {results};
          F1 = 0x00000000{src[2:]};
          F2 = sail_zeros(64);
          let raised : event = try {{ FSINA(32, FLOAT(ref F1), FLOAT(ref F2)); SINGLE_STEP }} catch {{
            Event(found) => found
          }};
          (raised, F2, FFLAGS.bits)
        }}
    """


@pytest.mark.parametrize(
    ("size", "src", "fstatus", "expected"),
    [
        # FCLASS sets the one bit of the class of src and clears every other bit of dst: negative infinity is bit 0,
        # positive normal bit 6, negative zero bit 3, a quiet NaN bit 9.
        (32, "0x00000000FF800000", "0x0000", "(SINGLE_STEP, 0x0000000000000001, 0x0000)"),
        (32, "0x000000003F800000", "0x0000", "(SINGLE_STEP, 0x0000000000000040, 0x0000)"),
        (32, "0x0000000080000000", "0x0000", "(SINGLE_STEP, 0x0000000000000008, 0x0000)"),
        (32, "0x000000007FC00000", "0x0000", "(SINGLE_STEP, 0x0000000000000200, 0x0000)"),
        # The fields of the encoding select the class: a subnormal is subnormal with FSTATUS.DAZ 1 (bit 5).
        (32, "0x0000000000000001", "0x0100", "(SINGLE_STEP, 0x0000000000000020, 0x0000)"),
        # A signaling NaN is bit 8 and generates no cause.
        (32, "0x000000007F800001", "0x0000", "(SINGLE_STEP, 0x0000000000000100, 0x0000)"),
        # The D negative normal -1.0 is bit 1; D positive infinity is bit 7.
        (64, "0xBFF0000000000000", "0x0000", "(SINGLE_STEP, 0x0000000000000002, 0x0000)"),
        (64, "0x7FF0000000000000", "0x0000", "(SINGLE_STEP, 0x0000000000000080, 0x0000)"),
    ],
)
def test_fclass_sets_the_bit_of_the_class_of_src(
    make_tree: Any, size: int, src: str, fstatus: str, expected: str
) -> None:
    tree = make_tree(["fclass"])
    setup = f"FSTATUS = Mk_FSTATUS_value({fstatus}); F1 = {src}; R2 = 0xFFFFFFFFFFFFFFFF;"
    scenario = _execute("FCLASS_FORM0", f"size = {size}, src = ref F1, dst = ref R2", setup, "R2")
    assert tree.evaluate(scenario, "scenario()") == expected
