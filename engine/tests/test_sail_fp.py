"""The Sail model of the FP and FPTRANSA instructions: operands, conversions and results of the FP chapters."""

from __future__ import annotations

from typing import Any

import pytest
from sail_scenarios import PAGED, as_record, encoded, store

from bedrock.errors import LoadError
from bedrock.statement.assemble import Assembler

FP_STATE = """
          FSTATUS = Mk_FSTATUS_value(0x0000);
          FFLAGS = Mk_FFLAGS_value(0x0000);
          FP_STATE_MODIFIED = 0b0;
"""

# The compact values of the FEA immediates in the U-268 layout: immsf and immdf.
IMMSF = "0b0011110"
IMMDF = "0b0011111"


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
          }} catch {{ Event(found, _) => found }};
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
    shared_tree: Any, size: int, compact: str, payload: str, f1: str, fstatus: str, expected: str
) -> None:
    tree = shared_tree(["fadd"])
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
            Event(found, _) => found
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
    shared_tree: Any, form: int, size: int, source: str, read: str, expected: str
) -> None:
    tree = shared_tree(["fcvts"])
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
def test_fcvts_to_h_writes_the_bytes_of_h_to_memory(shared_tree: Any, source: str, expected: str) -> None:
    tree = shared_tree(["fcvts"])
    scenario = f"""
        val scenario : unit -> (event, bits(16), bits(16))
        function scenario() = {{
          {FP_STATE}
          pabits = 40;
          PTCR = Mk_PTCR_value(sail_zeros(64));
          DS = Mk_SEGMENT_value(0x0000000000003FFE);
          F1 = {source};
          let raised : event = try {{
            FCVTS_TO_FLOAT(16, FLOAT(ref F1), Memory(implicit_location(ref DS, 0x0000000000002000)));
            SINGLE_STEP
          }} catch {{ Event(found, _) => found }};
          (raised, emulator_read(64, 0x0000000000002000, 2), FFLAGS.bits)
        }}
    """
    assert tree.evaluate(scenario, "scenario()") == expected


def test_the_operation_of_fcvts_shows_each_function_that_its_forms_call(shared_tree: Any) -> None:
    # U-245: the forms of FCVTS name their functions, and the Operation shows each in form order.
    tree = shared_tree(["fcvts"])
    operation = tree.reference().operations["isa/extensions/FP/instructions/FCVTS"]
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
          let raised : event = try {{ execute({clause}(operands)); SINGLE_STEP }} catch {{ Event(found, _) => found }};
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
    shared_tree: Any, lhs: str, rhs: str, fstatus: str, expected: str
) -> None:
    tree = shared_tree(["fcmp"])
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
def test_fmin_selects_the_lesser_numeric_operand(shared_tree: Any, dst: str, src: str, expected: str) -> None:
    tree = shared_tree(["fmin"])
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
def test_fint_rounds_to_an_integral_value(shared_tree: Any, src: str, fstatus: str, expected: str) -> None:
    tree = shared_tree(["fint"])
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
def test_fabs_clears_the_sign_of_src(shared_tree: Any, src: str, expected: str) -> None:
    tree = shared_tree(["fabs"])
    setup = f"F1 = 0x00000000{src[2:]}; F2 = sail_zeros(64);"
    scenario = _execute("FABS_FORM0", "size = 32, src = ref F1, dst = ref F2", setup, "F2")
    assert tree.evaluate(scenario, "scenario()") == expected


def test_fabs_commits_the_causes_of_the_conversion_of_an_fea_immediate(shared_tree: Any) -> None:
    # FABS cause NV: the conversion of the immsf signaling NaN 0x7F800001 to D generates NV.
    tree = shared_tree(["fabs"])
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
def test_fsina_gives_the_special_values_of_its_contract(
    shared_tree: Any, src: str, fstatus: str, expected: str
) -> None:
    tree = shared_tree(["fsina"])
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
    shared_tree: Any, src: str, result: str, fstatus: str, expected: str
) -> None:
    tree = shared_tree(["fsina"])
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
            Event(found, _) => found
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
    shared_tree: Any, size: int, src: str, fstatus: str, expected: str
) -> None:
    tree = shared_tree(["fclass"])
    setup = f"FSTATUS = Mk_FSTATUS_value({fstatus}); F1 = {src}; R2 = 0xFFFFFFFFFFFFFFFF;"
    scenario = _execute("FCLASS_FORM0", f"size = {size}, src = ref F1, dst = ref R2", setup, "R2")
    assert tree.evaluate(scenario, "scenario()") == expected


def _s(value: str) -> str:
    """An F register holding the S encoding value."""
    return f"0x00000000{value[2:]}"


def _src_dst(clause: str, dst: str, src: str, fstatus: str = "0x0000", size: int = 32) -> str:
    """A scenario that executes the register form clause with src in F1 and dst in F2 and gives the event or
    SINGLE_STEP, F2 and FFLAGS.
    """
    setup = f"FSTATUS = Mk_FSTATUS_value({fstatus}); F1 = {src}; F2 = {dst};"
    return _execute(clause, f"size = {size}, src = ref F1, dst = ref F2", setup, "F2")


@pytest.mark.parametrize(
    ("instruction", "clause", "dst", "src", "fstatus", "expected"),
    [
        # FSUB writes dst - src: 3 - 1 is 2.
        ("fsub", "FSUB_FORM0", "0x40400000", "0x3F800000", "0x0000", "(SINGLE_STEP, 0x0000000040000000, 0x0000)"),
        # Infinities of the same sign give the default NaN and NV.
        ("fsub", "FSUB_FORM0", "0x7F800000", "0x7F800000", "0x0000", "(SINGLE_STEP, 0x000000007FC00000, 0x0010)"),
        # x - x is +0, and -0 in the direction TOWARD_NEGATIVE.
        ("fsub", "FSUB_FORM0", "0x3F800000", "0x3F800000", "0x0000", "(SINGLE_STEP, 0x0000000000000000, 0x0000)"),
        ("fsub", "FSUB_FORM0", "0x3F800000", "0x3F800000", "0x0040", "(SINGLE_STEP, 0x0000000080000000, 0x0000)"),
        # FMUL: 1.5 x 2 is 3; 0 x infinity gives the default NaN and NV; -2 x +0 is -0.
        ("fmul", "FMUL_FORM0", "0x3FC00000", "0x40000000", "0x0000", "(SINGLE_STEP, 0x0000000040400000, 0x0000)"),
        ("fmul", "FMUL_FORM0", "0x00000000", "0x7F800000", "0x0000", "(SINGLE_STEP, 0x000000007FC00000, 0x0010)"),
        ("fmul", "FMUL_FORM0", "0xC0000000", "0x00000000", "0x0000", "(SINGLE_STEP, 0x0000000080000000, 0x0000)"),
        # 2^127 x 4 overflows: +infinity, OF and NX.
        ("fmul", "FMUL_FORM0", "0x7F000000", "0x40800000", "0x0000", "(SINGLE_STEP, 0x000000007F800000, 0x0005)"),
        # FDIV writes dst / src: 1 / 3 rounds to 0x3EAAAAAB and generates NX.
        ("fdiv", "FDIV_FORM0", "0x3F800000", "0x40400000", "0x0000", "(SINGLE_STEP, 0x000000003EAAAAAB, 0x0001)"),
        # A finite nonzero dst divided by a zero is an infinity with DZ; -1 / +0 is -infinity.
        ("fdiv", "FDIV_FORM0", "0xBF800000", "0x00000000", "0x0000", "(SINGLE_STEP, 0x00000000FF800000, 0x0008)"),
        # 0 / 0 and infinity / infinity give the default NaN and NV.
        ("fdiv", "FDIV_FORM0", "0x00000000", "0x80000000", "0x0000", "(SINGLE_STEP, 0x000000007FC00000, 0x0010)"),
        ("fdiv", "FDIV_FORM0", "0xFF800000", "0x7F800000", "0x0000", "(SINGLE_STEP, 0x000000007FC00000, 0x0010)"),
        # FMAX selects the greater numeric operand, the numeric one of a NaN and a number, and +0 of +0 and -0.
        ("fmax", "FMAX_FORM0", "0x3F800000", "0x40000000", "0x0000", "(SINGLE_STEP, 0x0000000040000000, 0x0000)"),
        ("fmax", "FMAX_FORM0", "0x7FC00000", "0x3F800000", "0x0000", "(SINGLE_STEP, 0x000000003F800000, 0x0000)"),
        ("fmax", "FMAX_FORM0", "0x80000000", "0x00000000", "0x0000", "(SINGLE_STEP, 0x0000000000000000, 0x0000)"),
        # When both are NaNs, the NaN Results rules select dst quieted; a signaling NaN generates NV.
        ("fmax", "FMAX_FORM0", "0x7F800002", "0x7FC00003", "0x0000", "(SINGLE_STEP, 0x000000007FC00002, 0x0010)"),
    ],
)
def test_the_arithmetic_of_dst_and_src(
    shared_tree: Any, instruction: str, clause: str, dst: str, src: str, fstatus: str, expected: str
) -> None:
    tree = shared_tree([instruction])
    assert tree.evaluate(_src_dst(clause, _s(dst), _s(src), fstatus), "scenario()") == expected


def test_fdiv_divides_in_d(shared_tree: Any) -> None:
    # 1 / 3 in D rounds to 0x3FD5555555555555 and generates NX.
    tree = shared_tree(["fdiv"])
    scenario = _src_dst("FDIV_FORM0", "0x3FF0000000000000", "0x4008000000000000", size=64)
    assert tree.evaluate(scenario, "scenario()") == "(SINGLE_STEP, 0x3FD5555555555555, 0x0001)"


@pytest.mark.parametrize(
    ("instruction", "clause", "dst", "src", "size", "expected"),
    [
        # Overflow and Tininess: +infinity + 1.0 is the exact result +infinity. It does not overflow, so OF_EN and NX_EN
        # (0x0005) raise no event, and no flag is set.
        ("fadd", "FADD_FORM0", _s("0x7F800000"), _s("0x3F800000"), 32, "(SINGLE_STEP, 0x000000007F800000, 0x0000)"),
        (
            "fmul",
            "FMUL_FORM0",
            "0xFFF0000000000000",
            "0x4000000000000000",
            64,
            "(SINGLE_STEP, 0xFFF0000000000000, 0x0000)",
        ),
        # -1.0 / +0 is the exact result -infinity: DZ only, and with OF_EN and NX_EN set no event.
        ("fdiv", "FDIV_FORM0", _s("0xBF800000"), _s("0x00000000"), 32, "(SINGLE_STEP, 0x00000000FF800000, 0x0008)"),
    ],
)
def test_an_infinite_exact_result_is_exact(
    shared_tree: Any, instruction: str, clause: str, dst: str, src: str, size: int, expected: str
) -> None:
    tree = shared_tree([instruction])
    scenario = _src_dst(clause, dst, src, fstatus="0x0005", size=size)
    assert tree.evaluate(scenario, "scenario()") == expected


@pytest.mark.parametrize(
    ("instruction", "clause", "dst", "src", "expected"),
    [
        # FMOD truncates the quotient: 5.5 mod 2 is 1.5 and -5.5 mod 2 is -1.5.
        ("fmod", "FMOD_FORM1", "0x40B00000", "0x40000000", "(SINGLE_STEP, 0x000000003FC00000, 0x0000)"),
        ("fmod", "FMOD_FORM1", "0xC0B00000", "0x40000000", "(SINGLE_STEP, 0x00000000BFC00000, 0x0000)"),
        # A zero result has the sign of dst: -4 mod 2 is -0.
        ("fmod", "FMOD_FORM1", "0xC0800000", "0x40000000", "(SINGLE_STEP, 0x0000000080000000, 0x0000)"),
        # An infinite dst or a zero src gives the default NaN and NV; an infinite src with a finite dst gives dst.
        ("fmod", "FMOD_FORM1", "0x7F800000", "0x40000000", "(SINGLE_STEP, 0x000000007FC00000, 0x0010)"),
        ("fmod", "FMOD_FORM1", "0x3F800000", "0x00000000", "(SINGLE_STEP, 0x000000007FC00000, 0x0010)"),
        ("fmod", "FMOD_FORM1", "0x3F800000", "0xFF800000", "(SINGLE_STEP, 0x000000003F800000, 0x0000)"),
        # FREM rounds the quotient to the nearest integer: 5.5 / 2 = 2.75 gives q = 3 and the remainder -0.5.
        ("frem", "FREM_FORM1", "0x40B00000", "0x40000000", "(SINGLE_STEP, 0x00000000BF000000, 0x0000)"),
        # Ties go to even: 5 / 2 = 2.5 gives q = 2 and 1; 7 / 2 = 3.5 gives q = 4 and -1.
        ("frem", "FREM_FORM1", "0x40A00000", "0x40000000", "(SINGLE_STEP, 0x000000003F800000, 0x0000)"),
        ("frem", "FREM_FORM1", "0x40E00000", "0x40000000", "(SINGLE_STEP, 0x00000000BF800000, 0x0000)"),
        # FSCALE: 3 x 2^trunc(-2.5) is 0.75.
        ("fscale", "FSCALE_FORM1", "0x40400000", "0xC0200000", "(SINGLE_STEP, 0x000000003F400000, 0x0000)"),
        # A source of +infinity with a zero dst gives the default NaN and NV; -infinity with a finite dst gives a zero
        # of the sign of dst.
        ("fscale", "FSCALE_FORM1", "0x00000000", "0x7F800000", "(SINGLE_STEP, 0x000000007FC00000, 0x0010)"),
        ("fscale", "FSCALE_FORM1", "0xC0000000", "0xFF800000", "(SINGLE_STEP, 0x0000000080000000, 0x0000)"),
        # 1 x 2^(10^30) overflows: +infinity, OF and NX. 1 x 2^(-10^30) underflows to +0: UF and NX.
        ("fscale", "FSCALE_FORM1", "0x3F800000", "0x7149F2CA", "(SINGLE_STEP, 0x000000007F800000, 0x0005)"),
        ("fscale", "FSCALE_FORM1", "0x3F800000", "0xF149F2CA", "(SINGLE_STEP, 0x0000000000000000, 0x0003)"),
    ],
)
def test_the_remainders_and_the_scale_of_dst(
    shared_tree: Any, instruction: str, clause: str, dst: str, src: str, expected: str
) -> None:
    tree = shared_tree([instruction])
    assert tree.evaluate(_src_dst(clause, _s(dst), _s(src)), "scenario()") == expected


@pytest.mark.parametrize(
    ("instruction", "clause", "src", "fstatus", "expected"),
    [
        # FSQRT: the root of 4 is 2; of 2 it rounds to 0x3FB504F3 with NX; of -0 it is -0.
        ("fsqrt", "FSQRT_FORM0", "0x40800000", "0x0000", "(SINGLE_STEP, 0x0000000040000000, 0x0000)"),
        ("fsqrt", "FSQRT_FORM0", "0x40000000", "0x0000", "(SINGLE_STEP, 0x000000003FB504F3, 0x0001)"),
        ("fsqrt", "FSQRT_FORM0", "0x80000000", "0x0000", "(SINGLE_STEP, 0x0000000080000000, 0x0000)"),
        # A source less than zero gives the default NaN and NV.
        ("fsqrt", "FSQRT_FORM0", "0xBF800000", "0x0000", "(SINGLE_STEP, 0x000000007FC00000, 0x0010)"),
        # FGETEXP: the S subnormal 2^-130 gives -130, 8 gives 3, a zero gives -infinity with DZ and -infinity gives
        # +infinity.
        ("fgetexp", "FGETEXP_FORM1", "0x00080000", "0x0000", "(SINGLE_STEP, 0x00000000C3020000, 0x0000)"),
        ("fgetexp", "FGETEXP_FORM1", "0x41000000", "0x0000", "(SINGLE_STEP, 0x0000000040400000, 0x0000)"),
        ("fgetexp", "FGETEXP_FORM1", "0x80000000", "0x0000", "(SINGLE_STEP, 0x00000000FF800000, 0x0008)"),
        ("fgetexp", "FGETEXP_FORM1", "0xFF800000", "0x0000", "(SINGLE_STEP, 0x000000007F800000, 0x0000)"),
        # With FSTATUS.DAZ 1, the subnormal is a zero after the DAZ step.
        ("fgetexp", "FGETEXP_FORM1", "0x00080000", "0x0100", "(SINGLE_STEP, 0x00000000FF800000, 0x0008)"),
        # FGETMAN: the S subnormal 3 x 2^-130 gives 1.5; -12 gives -1.5; an infinity gives itself.
        ("fgetman", "FGETMAN_FORM1", "0x00180000", "0x0000", "(SINGLE_STEP, 0x000000003FC00000, 0x0000)"),
        ("fgetman", "FGETMAN_FORM1", "0xC1400000", "0x0000", "(SINGLE_STEP, 0x00000000BFC00000, 0x0000)"),
        ("fgetman", "FGETMAN_FORM1", "0xFF800000", "0x0000", "(SINGLE_STEP, 0x00000000FF800000, 0x0000)"),
        # The integral roundings generate no NX: FCEIL 1.25 is 2 and -0.5 is -0; FFLOOR -1.25 is -2.
        ("fceil", "FCEIL_FORM0", "0x3FA00000", "0x0000", "(SINGLE_STEP, 0x0000000040000000, 0x0000)"),
        ("fceil", "FCEIL_FORM0", "0xBF000000", "0x0000", "(SINGLE_STEP, 0x0000000080000000, 0x0000)"),
        ("ffloor", "FFLOOR_FORM0", "0xBFA00000", "0x0000", "(SINGLE_STEP, 0x00000000C0000000, 0x0000)"),
        # FTRUNC rounds toward zero: -1.75 is -1 and 2.5 is 2.
        ("ftrunc", "FTRUNC_FORM0", "0xBFE00000", "0x0000", "(SINGLE_STEP, 0x00000000BF800000, 0x0000)"),
        ("ftrunc", "FTRUNC_FORM0", "0x40200000", "0x0000", "(SINGLE_STEP, 0x0000000040000000, 0x0000)"),
        # FROUND rounds to the nearest, ties to even, in every FSTATUS.RM: 2.5 is 2 and 3.5 is 4.
        ("fround", "FROUND_FORM0", "0x40200000", "0x0060", "(SINGLE_STEP, 0x0000000040000000, 0x0000)"),
        ("fround", "FROUND_FORM0", "0x40600000", "0x0000", "(SINGLE_STEP, 0x0000000040800000, 0x0000)"),
        # A signaling NaN gives itself quieted and NV.
        ("fceil", "FCEIL_FORM0", "0x7F800001", "0x0000", "(SINGLE_STEP, 0x000000007FC00001, 0x0010)"),
        # FNEG complements the sign bit; a signaling NaN keeps its kind and generates no cause.
        ("fneg", "FNEG_FORM0", "0x3F800000", "0x0000", "(SINGLE_STEP, 0x00000000BF800000, 0x0000)"),
        ("fneg", "FNEG_FORM0", "0x7F800001", "0x0000", "(SINGLE_STEP, 0x00000000FF800001, 0x0000)"),
        # FMOV copies the encoding: a signaling NaN, or a subnormal with FSTATUS.DAZ 1, keeps its bits.
        ("fmov", "FMOV_FORM0", "0x7F800001", "0x0000", "(SINGLE_STEP, 0x000000007F800001, 0x0000)"),
        ("fmov", "FMOV_FORM0", "0x00080000", "0x0100", "(SINGLE_STEP, 0x0000000000080000, 0x0000)"),
    ],
)
def test_the_operations_of_src(
    shared_tree: Any, instruction: str, clause: str, src: str, fstatus: str, expected: str
) -> None:
    tree = shared_tree([instruction])
    scenario = _src_dst(clause, "0x0000000000000000", _s(src), fstatus)
    assert tree.evaluate(scenario, "scenario()") == expected


@pytest.mark.parametrize(
    ("instruction", "dst", "expected"),
    [
        # With lhs 2 and rhs 3: FMADD gives 6 + dst, FMSUB 6 - dst, FNMADD -6 - dst, FNMSUB dst - 6.
        ("fmadd", "0x3F800000", "(SINGLE_STEP, 0x0000000040E00000, 0x0000)"),
        ("fmsub", "0x3F800000", "(SINGLE_STEP, 0x0000000040A00000, 0x0000)"),
        ("fnmadd", "0x3F800000", "(SINGLE_STEP, 0x00000000C0E00000, 0x0000)"),
        ("fnmsub", "0x3F800000", "(SINGLE_STEP, 0x00000000C0A00000, 0x0000)"),
        # An exact zero: 6 - 6 is +0.
        ("fmsub", "0x40C00000", "(SINGLE_STEP, 0x0000000000000000, 0x0000)"),
        # An infinite dst gives an infinity of the sign that the instruction gives it: FMSUB 6 - (+infinity).
        ("fmsub", "0x7F800000", "(SINGLE_STEP, 0x00000000FF800000, 0x0000)"),
    ],
)
def test_the_fused_operations_round_once(shared_tree: Any, instruction: str, dst: str, expected: str) -> None:
    tree = shared_tree([instruction])
    clause = f"{instruction.upper()}_FORM0"
    setup = f"F1 = {_s('0x40000000')}; F3 = {_s('0x40400000')}; F2 = {_s(dst)};"
    scenario = _execute(clause, "size = 32, lhs = ref F1, rhs = ref F3, dst = ref F2", setup, "F2")
    assert tree.evaluate(scenario, "scenario()") == expected


@pytest.mark.parametrize(
    ("instruction", "lhs", "dst", "expected"),
    [
        # FMSUB: (+infinity x 1) - (+infinity) is invalid; FNMADD: -(+infinity x 1) - (-infinity) is invalid;
        # FNMSUB: dst - (+infinity x 1) with dst +infinity is invalid. Each gives the default NaN and NV.
        ("fmsub", "0x7F800000", "0x7F800000", "(SINGLE_STEP, 0x000000007FC00000, 0x0010)"),
        ("fnmadd", "0x7F800000", "0xFF800000", "(SINGLE_STEP, 0x000000007FC00000, 0x0010)"),
        ("fnmsub", "0x7F800000", "0x7F800000", "(SINGLE_STEP, 0x000000007FC00000, 0x0010)"),
        # FNMADD with infinities of the same sign is not invalid: -(+infinity) - (+infinity) is -infinity.
        ("fnmadd", "0x7F800000", "0x7F800000", "(SINGLE_STEP, 0x00000000FF800000, 0x0000)"),
    ],
)
def test_the_fused_operations_with_infinities(
    shared_tree: Any, instruction: str, lhs: str, dst: str, expected: str
) -> None:
    tree = shared_tree([instruction])
    clause = f"{instruction.upper()}_FORM0"
    setup = f"F1 = {_s(lhs)}; F3 = {_s('0x3F800000')}; F2 = {_s(dst)};"
    scenario = _execute(clause, "size = 32, lhs = ref F1, rhs = ref F3, dst = ref F2", setup, "F2")
    assert tree.evaluate(scenario, "scenario()") == expected


def test_fcopysign_gives_magnitude_the_sign_of_sign(shared_tree: Any) -> None:
    tree = shared_tree(["fcopysign"])
    setup = f"F1 = {_s('0x80000000')}; F2 = {_s('0x3FC00000')}; F3 = sail_zeros(64);"
    scenario = _execute("FCOPYSIGN_FORM0", "size = 32, sign = ref F1, magnitude = ref F2, dst = ref F3", setup, "F3")
    assert tree.evaluate(scenario, "scenario()") == "(SINGLE_STEP, 0x00000000BFC00000, 0x0000)"


@pytest.mark.parametrize(
    ("src", "expected"),
    [
        # FTEST writes the flags of the relation of src to +0: less sets N and C, zero sets Z, a NaN sets V.
        ("0xBF800000", "(SINGLE_STEP, 0x0000000000000006, 0x0000)"),
        ("0x80000000", "(SINGLE_STEP, 0x0000000000000008, 0x0000)"),
        ("0x3F800000", "(SINGLE_STEP, 0x0000000000000000, 0x0000)"),
        # A signaling NaN generates NV.
        ("0x7F800001", "(SINGLE_STEP, 0x0000000000000001, 0x0010)"),
    ],
)
def test_ftest_writes_the_flags_of_src_against_zero(shared_tree: Any, src: str, expected: str) -> None:
    tree = shared_tree(["ftest"])
    setup = f"FLAGS = Mk_FLAGS_value(0x000F); F1 = {_s(src)};"
    scenario = _execute("FTEST_FORM1", "size = 32, src = ref F1", setup, "sail_zero_extend(FLAGS.bits, 64)")
    assert tree.evaluate(scenario, "scenario()") == expected


@pytest.mark.parametrize(
    ("instruction", "value", "hi", "expected"),
    [
        # With lo 1: FBNDII [1, 2] holds 1 and 2; Z, N and C are 0 and V is 0 inside.
        ("fbndii", "0x3F800000", "0x40000000", "0x0000000000000000"),
        ("fbndii", "0x40000000", "0x40000000", "0x0000000000000000"),
        ("fbndii", "0x40200000", "0x40000000", "0x0000000000000001"),
        # FBNDIX [1, 2) does not hold 2; FBNDXI (1, 2] does not hold 1; FBNDXX (1, 2) holds 1.5.
        ("fbndix", "0x40000000", "0x40000000", "0x0000000000000001"),
        ("fbndxi", "0x3F800000", "0x40000000", "0x0000000000000001"),
        ("fbndxx", "0x3FC00000", "0x40000000", "0x0000000000000000"),
        # A NaN bound sets V.
        ("fbndii", "0x3FC00000", "0x7FC00000", "0x0000000000000001"),
    ],
)
def test_the_fbnd_instructions_set_v_outside_their_interval(
    shared_tree: Any, instruction: str, value: str, hi: str, expected: str
) -> None:
    tree = shared_tree([instruction])
    setup = f"FLAGS = Mk_FLAGS_value(0x000F); F1 = {_s('0x3F800000')}; F2 = {_s(value)}; F3 = {_s(hi)};"
    flags = "sail_zero_extend(FLAGS.bits, 64)"
    fields = "size = 32, lo = ref F1, value = ref F2, hi = ref F3"
    scenario = _execute(f"{instruction.upper()}_FORM0", fields, setup, flags)
    assert tree.evaluate(scenario, "scenario()") == f"(SINGLE_STEP, {expected}, 0x0000)"


def test_fclr_writes_positive_zero_to_all_64_bits(shared_tree: Any) -> None:
    tree = shared_tree(["fclr"])
    scenario = _execute("FCLR_FORM0", "dst = ref F2", "F2 = 0xFFFFFFFFFFFFFFFF;", "F2")
    assert tree.evaluate(scenario, "scenario()") == "(SINGLE_STEP, 0x0000000000000000, 0x0000)"


def test_fxchg_exchanges_all_64_bits(shared_tree: Any) -> None:
    tree = shared_tree(["fxchg"])
    setup = "F1 = 0x1111111111111111; F2 = 0x2222222222222222;"
    # F1 then holds 0x2222... and F2 0x1111...: the low halves of F1 and F2 joined are 0x2222222211111111.
    scenario = _execute("FXCHG_FORM0", "first = ref F1, second = ref F2", setup, "F1[31 .. 0] @ F2[31 .. 0]")
    assert tree.evaluate(scenario, "scenario()") == "(SINGLE_STEP, 0x2222222211111111, 0x0000)"


@pytest.mark.parametrize(
    ("instruction", "setup", "expected"),
    [
        # RDFFLAGS and RDFSTATUS zero-extend the register to the destination.
        ("rdfflags", "FFLAGS = Mk_FFLAGS_value(0x0011);", "(SINGLE_STEP, 0x0000000000000011, 0x0011)"),
        ("rdfstatus", "FSTATUS = Mk_FSTATUS_value(0x0123);", "(SINGLE_STEP, 0x0000000000000123, 0x0000)"),
    ],
)
def test_the_reads_of_fp_status(shared_tree: Any, instruction: str, setup: str, expected: str) -> None:
    tree = shared_tree([instruction])
    scenario = _execute(f"{instruction.upper()}_FORM0", "dst = ref R1", f"{setup} R1 = 0xFFFFFFFFFFFFFFFF;", "R1")
    assert tree.evaluate(scenario, "scenario()") == expected


@pytest.mark.parametrize(
    ("instruction", "register", "expected"),
    [
        # WRFFLAGS and WRFSTATUS write the fields of the register from the low 16 bits of src, and reserved bits
        # stay 0. Each sets FP_STATE_MODIFIED.
        ("wrfflags", "FFLAGS", "(SINGLE_STEP, 0x000000000000001F, 0b1)"),
        ("wrfstatus", "FSTATUS", "(SINGLE_STEP, 0x00000000000003FF, 0b1)"),
    ],
)
def test_the_writes_of_fp_status(shared_tree: Any, instruction: str, register: str, expected: str) -> None:
    tree = shared_tree([instruction])
    scenario = f"""
        val scenario : unit -> (event, bits(64), bits(1))
        function scenario() = {{
          {FP_STATE}
          R1 = 0xFFFFFFFFFFFFFFFF;
          let raised : event = try {{
            execute({instruction.upper()}_FORM0(struct {{src = ref R1}})); SINGLE_STEP
          }} catch {{ Event(found, _) => found }};
          (raised, sail_zero_extend({register}.bits, 64), FP_STATE_MODIFIED)
        }}
    """
    assert tree.evaluate(scenario, "scenario()") == expected


_STACK = """
          pabits = 40;
          PTCR = Mk_PTCR_value(sail_zeros(64));
          SS = Mk_SEGMENT_value(0x0000000000003FFE);
          LKH = sail_zeros(64);
          LKL = sail_zeros(64);
          SP = 0x0000000000001000;
"""


def test_fpushp_writes_the_second_register_at_the_lower_address(shared_tree: Any) -> None:
    # Stack Memory example: the pair (F2, F3) at SP 0x1000; F3 goes to 0x0FF0 and F2 to 0x0FF8.
    tree = shared_tree(["fpushp"])
    scenario = f"""
        val scenario : unit -> (bits(64), bits(64), bits(64))
        function scenario() = {{
          {_STACK}
          F2 = 0x2222222222222222; F3 = 0x3333333333333333;
          FPUSHP(FLOAT_PAIR((ref F2, ref F3)));
          (SP, emulator_read(64, 0x0000000000000FF0, 8), emulator_read(64, 0x0000000000000FF8, 8))
        }}
    """
    assert tree.evaluate(scenario, "scenario()") == "(0x0000000000000FF0, 0x3333333333333333, 0x2222222222222222)"


def test_fpopp_takes_the_second_register_from_sp(shared_tree: Any) -> None:
    tree = shared_tree(["fpopp"])
    scenario = f"""
        val scenario : unit -> (bits(64), bits(64), bits(64), bits(1))
        function scenario() = {{
          {_STACK}
          {FP_STATE}
          let _ = emulator_write(64, 0x0000000000001000, 8, 0x3333333333333333);
          let _ = emulator_write(64, 0x0000000000001008, 8, 0x2222222222222222);
          FPOPP(FLOAT_PAIR((ref F2, ref F3)));
          (F2, F3, SP, FP_STATE_MODIFIED)
        }}
    """
    assert tree.evaluate(scenario, "scenario()") == (
        "(0x2222222222222222, 0x3333333333333333, 0x0000000000001010, 0b1)"
    )


def _direct(call: str, setup: str, result: str) -> str:
    """Makes setup, calls the function of a form and gives the event or SINGLE_STEP, result and FFLAGS."""
    return f"""
        val scenario : unit -> (event, bits(64), bits(16))
        function scenario() = {{
          {FP_STATE}
          {setup}
          let raised : event = try {{ {call}; SINGLE_STEP }} catch {{ Event(found, _) => found }};
          (raised, {result}, FFLAGS.bits)
        }}
    """


@pytest.mark.parametrize(
    ("instruction", "call", "setup", "result", "expected"),
    [
        # H 1.0 converts to D 1.0 exactly.
        (
            "fcvtd",
            "FCVTD_FROM_FLOAT(16, FLOAT(ref F1), FLOAT(ref F2))",
            "F1 = 0x0000000000003C00;",
            "F2",
            "(SINGLE_STEP, 0x3FF0000000000000, 0x0000)",
        ),
        # H -5.0 converts to the signed W -5, sign-extended in R2.
        (
            "fcvth",
            "FCVTH_TO_INTEGER(16, FLOAT(ref F1), GENERAL(ref R2))",
            "F1 = 0x000000000000C500;",
            "R2",
            "(SINGLE_STEP, 0xFFFFFFFFFFFFFFFB, 0x0000)",
        ),
        # S 2^32 is above the unsigned L range: the greatest value 0xFFFFFFFF with NV, zero-extended in R2.
        (
            "fcvtus",
            "FCVTUS_TO_INTEGER(32, FLOAT(ref F1), GENERAL(ref R2))",
            "F1 = 0x000000004F800000;",
            "R2",
            "(SINGLE_STEP, 0x00000000FFFFFFFF, 0x0010)",
        ),
        # S -1.0 is below the unsigned range: 0 with NV.
        (
            "fcvtus",
            "FCVTUS_TO_INTEGER(32, FLOAT(ref F1), GENERAL(ref R2))",
            "F1 = 0x00000000BF800000;",
            "R2",
            "(SINGLE_STEP, 0x0000000000000000, 0x0010)",
        ),
        # The unsigned Q 2^64 - 1 rounds to D 2^64 with NX.
        (
            "fcvtud",
            "FCVTUD_FROM_INTEGER(64, GENERAL(ref R1), FLOAT(ref F2))",
            "R1 = 0xFFFFFFFFFFFFFFFF;",
            "F2",
            "(SINGLE_STEP, 0x43F0000000000000, 0x0001)",
        ),
        # The unsigned B 255 converts to H 255 exactly.
        (
            "fcvtuh",
            "FCVTUH_FROM_INTEGER(8, GENERAL(ref R1), FLOAT(ref F2))",
            "R1 = 0x00000000000000FF;",
            "F2",
            "(SINGLE_STEP, 0x0000000000005BF8, 0x0000)",
        ),
    ],
)
def test_the_conversions_of_the_other_fp_formats(
    shared_tree: Any, instruction: str, call: str, setup: str, result: str, expected: str
) -> None:
    tree = shared_tree([instruction])
    assert tree.evaluate(
        _direct(call, setup + " R2 = 0xAAAAAAAAAAAAAAAA; F2 = sail_zeros(64);", result), "scenario()"
    ) == (expected)


@pytest.mark.parametrize(
    ("condition", "expected"),
    [
        # A true condition copies the immediate and commits the causes of its conversion.
        ("CONDITION_CODE_T", "(SINGLE_STEP, 0x000000003F800000, 0x0001, false)"),
        # A false condition stops FMOVcc: F2 keeps its value and the causes of the conversion take no effect.
        ("CONDITION_CODE_F", "(SINGLE_STEP, 0x0000000000000000, 0x0000, false)"),
    ],
)
def test_fmovcc_takes_the_causes_of_an_fea_immediate_only_when_it_moves(
    shared_tree: Any, condition: str, expected: str
) -> None:
    tree = shared_tree(["fmovcc"])
    scenario = f"""
        val scenario : unit -> (event, bits(64), bits(16), bool)
        function scenario() = {{
          {FP_STATE}
          F2 = sail_zeros(64);
          fp_operand_causes = {{no_causes with NX = true}};
          let raised : event = try {{
            FMOVcc(32, {condition}, Immediate(0x3F800000), FLOAT(ref F2));
            SINGLE_STEP
          }} catch {{ Event(found, _) => found }};
          (raised, F2, FFLAGS.bits, fp_operand_causes.NX)
        }}
    """
    assert tree.evaluate(scenario, "scenario()") == expected


def test_fmovcc_copies_the_whole_register_only_when_the_condition_holds(shared_tree: Any) -> None:
    tree = shared_tree(["fmovcc"])
    setup = "F1 = 0x0123456789ABCDEF; F2 = sail_zeros(64);"
    assert (
        tree.evaluate(
            _direct("FMOVcc_REGISTER(CONDITION_CODE_T, FLOAT(ref F1), FLOAT(ref F2))", setup, "F2"), "scenario()"
        )
        == "(SINGLE_STEP, 0x0123456789ABCDEF, 0x0000)"
    )
    assert (
        tree.evaluate(
            _direct("FMOVcc_REGISTER(CONDITION_CODE_F, FLOAT(ref F1), FLOAT(ref F2))", setup, "F2"), "scenario()"
        )
        == "(SINGLE_STEP, 0x0000000000000000, 0x0000)"
    )


@pytest.mark.parametrize(
    ("size", "constant", "expected"),
    [
        # FMOVCR constant table: PI is 0x40490FDB in S and TEN is 0x4024000000000000 in D.
        (32, "PI", "(SINGLE_STEP, 0x0000000040490FDB, 0x0000)"),
        (64, "TEN", "(SINGLE_STEP, 0x4024000000000000, 0x0000)"),
        # NEG_ZERO keeps its sign: the encoding has only the sign bit set.
        (32, "NEG_ZERO", "(SINGLE_STEP, 0x0000000080000000, 0x0000)"),
    ],
)
def test_fmovcr_writes_the_encoding_that_the_constant_table_gives(
    shared_tree: Any, size: int, constant: str, expected: str
) -> None:
    tree = shared_tree(["fmovcr"])
    fields = f"size = {size}, fconst_id = FMOVCR_CONSTANT_{constant}, dst = ref F2"
    scenario = _execute("FMOVCR_FORM0", fields, "F2 = 0xFFFFFFFFFFFFFFFF;", "F2")
    assert tree.evaluate(scenario, "scenario()") == expected


def _fmovcr_decode(record: str) -> str:
    """A scenario that decodes record: "NEG_ZERO" for FMOVCR of NEG_ZERO, "RESERVED_INSTRUCTION_ENCODING", or another
    string.
    """
    return f"""
        val scenario : unit -> string
        function scenario() = {{
          CPUID_EXTENSION_DIRECTORY_FEATURES = [Mk_CPUID_EXTENSION_DIRECTORY_FEATURES_value(sail_zeros(64))
            with FP = 0b1];
          try {{
            match decode({record}) {{
              FMOVCR_FORM0(fields) => match fields.fconst_id {{ FMOVCR_CONSTANT_NEG_ZERO => "NEG_ZERO", _ => "other" }},
              _ => "other",
            }}
          }} catch {{ Event(RESERVED_INSTRUCTION_ENCODING, _) => "RESERVED_INSTRUCTION_ENCODING", _ => "event" }}
        }}
    """


def test_fmovcr_decodes_a_constant_id_of_its_table(make_tree: Any, assembler: Assembler) -> None:
    tree = make_tree(["fmovcr"])
    record = as_record(assembler.assemble("FMOVCR.S 0x01, F2").data)
    assert tree.evaluate(_fmovcr_decode(record), "scenario()") == '"NEG_ZERO"'


@pytest.mark.parametrize("constant_id", [0x41, 0x0A])
def test_fmovcr_decodes_only_a_constant_id_of_its_table(make_tree: Any, constant_id: int) -> None:
    # Decode Results items 6 and 9: a payload table operand allows only the values of its table, and the whole payload
    # is the ID, so 0x41 is not NEG_ZERO and 0x0A is not in the table. The assembler gives no line with such an ID, so
    # the bytes of FMOVCR.S <constant_id>, F2 are written here.
    tree = make_tree(["fmovcr"])
    record = as_record(encoded("110001", "11101100100" + "0" + "00" + "0010", bytes([constant_id])))
    assert tree.evaluate(_fmovcr_decode(record), "scenario()") == '"RESERVED_INSTRUCTION_ENCODING"'


_RECORD_MEMORY = """
          pabits = 40;
          PTCR = Mk_PTCR_value(sail_zeros(64));
          platform_device_base = sail_zeros(64);
          platform_device_limit = sail_zeros(64);
          DS = Mk_SEGMENT_value(0x0000000000003FFE);
          R1 = 0x0000000000002000;
"""


def _fp_record(setup: str, between: str) -> str:
    """A scenario that makes setup, executes FSAVE [R1] with R1 0x2000, makes between and executes FRESTORE [R1]. It
    gives F5, FFLAGS, FSTATUS and FP_STATE_MODIFIED after FRESTORE.
    """
    return f"""
        val scenario : unit -> (bits(64), bits(16), bits(16), bits(1))
        function scenario() = {{
          {FP_STATE}
          {_RECORD_MEMORY}
          {setup}
          FSAVE(GENERAL(ref R1));
          {between}
          FRESTORE(GENERAL(ref R1));
          (F5, FFLAGS.bits, FSTATUS.bits, FP_STATE_MODIFIED)
        }}
    """


def test_frestore_of_a_modified_save_gives_back_the_floating_point_state(shared_tree: Any) -> None:
    # Presence Bitmap: FSAVE of modified state sets the bits; FRESTORE reads each slot and leaves the state modified.
    tree = shared_tree(["fsave", "frestore"])
    setup = (
        "F5 = 0x3FF0000000000000; FFLAGS = Mk_FFLAGS_value(0x0005); FSTATUS = Mk_FSTATUS_value(0x0200);"
        " FP_STATE_MODIFIED = 0b1;"
    )
    between = "F5 = sail_zeros(64); FFLAGS = Mk_FFLAGS_value(0x0000); FSTATUS = Mk_FSTATUS_value(0x0000);"
    assert tree.evaluate(_fp_record(setup, between), "scenario()") == ("(0x3FF0000000000000, 0x0005, 0x0200, 0b1)")


def test_frestore_of_a_clean_save_installs_the_initial_state(shared_tree: Any) -> None:
    # Presence Bitmap example: FSAVE of initial state writes an all-clear bitmap; FRESTORE installs positive zero in
    # F0 through F15 and 0 in FFLAGS and FSTATUS, and the floating-point state is not modified after it.
    tree = shared_tree(["fsave", "frestore"])
    between = "F5 = 0x4000000000000000; FFLAGS = Mk_FFLAGS_value(0x0001); FP_STATE_MODIFIED = 0b1;"
    assert tree.evaluate(_fp_record("", between), "scenario()") == "(0x0000000000000000, 0x0000, 0x0000, 0b0)"


def test_frestore_of_a_clean_save_installs_the_initial_values_of_the_presence_fields(make_tree: Any) -> None:
    # Presence Bitmap section: a clear bit gives the initial value that the field row gives.
    tree = make_tree(["fsave", "frestore"])
    record = "isa/extensions/fp/state_records/user.yaml"
    tree.replace(record, "end: F15}, initial: 0,", "end: F15}, initial: 0x3FF0000000000000,")
    tree.replace(record, "end: FFLAGS}, initial: 0,", "end: FFLAGS}, initial: 5,")
    tree.replace(record, "end: FSTATUS}, initial: 0,", "end: FSTATUS}, initial: 0x200,")
    between = "F5 = 0x4000000000000000; FP_STATE_MODIFIED = 0b1;"
    assert tree.evaluate(_fp_record("", between), "scenario()") == "(0x3FF0000000000000, 0x0005, 0x0200, 0b0)"


def test_an_initial_value_wider_than_its_register_is_refused(make_tree: Any) -> None:
    tree = make_tree(["fsave", "frestore"])
    tree.replace(
        "isa/extensions/fp/state_records/user.yaml", "end: FFLAGS}, initial: 0,", "end: FFLAGS}, initial: 0x10000,"
    )
    with pytest.raises(LoadError, match="initial value of FFLAGS is wider than"):
        tree.evaluate(_fp_record("", ""), "scenario()")


@pytest.mark.parametrize(
    ("presence", "expected"),
    [
        # The FFLAGS bit is clear: FRESTORE does not read the FFLAGS slot, whose reserved bit 5 is 1, and installs 0.
        (0x0FFFF, "(SINGLE_STEP, 0x0000)"),
        # The FFLAGS bit is set: the reserved bit 5 of the slot raises RESERVED_CONTROL_BITS (Record Access).
        (0x1FFFF, "(RESERVED_CONTROL_BITS, 0x0007)"),
    ],
)
def test_frestore_checks_only_the_slots_of_set_presence_bits(shared_tree: Any, presence: int, expected: str) -> None:
    tree = shared_tree(["frestore"])
    slots = [0] * 16 + [0x20, 0, presence, 0, 0, 0, 0, 0]
    data = b"".join(value.to_bytes(8, "little") for value in slots)
    scenario = f"""
        val scenario : unit -> (event, bits(16))
        function scenario() = {{
          {FP_STATE}
          {_RECORD_MEMORY}
          {store(0x2000, data)}
          FFLAGS = Mk_FFLAGS_value(0x0007);
          let raised : event = try {{ FRESTORE(GENERAL(ref R1)); SINGLE_STEP }} catch {{ Event(e, _) => e }};
          (raised, FFLAGS.bits)
        }}
    """
    assert tree.evaluate(scenario, "scenario()") == expected


def test_fbnd_joins_the_causes_of_both_immediate_bounds(shared_tree: Any) -> None:
    # The immdf 0.1 bound converts inexactly to S and generates NX; the exact immdf 2.0 bound does not erase it.
    tree = shared_tree(["fbndii"])
    setup = (
        f"FSTATUS = Mk_FSTATUS_value(0x0000); F1 = 0x000000003F800000;"
        f" let lo = FEA_decode({IMMDF}, sail_zeros(16), 0x3FB999999999999A);"
        f" let hi = FEA_decode({IMMDF}, sail_zeros(16), 0x4000000000000000);"
    )
    scenario = _execute("FBNDII_FORM2", "size = 32, lo = lo, value = ref F1, hi = hi", setup, "F1")
    assert tree.evaluate(scenario, "scenario()") == "(SINGLE_STEP, 0x000000003F800000, 0x0001)"


@pytest.mark.parametrize(
    ("instruction", "clause"),
    [("fmod", "FMOD_FORM1"), ("frem", "FREM_FORM1")],
)
def test_an_exact_subnormal_remainder_is_not_flushed(shared_tree: Any, instruction: str, clause: str) -> None:
    # 2^-126 (1 + 2^-23) by 2^-126 leaves the exact subnormal 2^-149; FSTATUS.FTZ 1 does not replace it (step 8).
    tree = shared_tree([instruction])
    scenario = _src_dst(clause, _s("0x00800001"), _s("0x00800000"), "0x0080")
    assert tree.evaluate(scenario, "scenario()") == "(SINGLE_STEP, 0x0000000000000001, 0x0000)"


@pytest.mark.parametrize(
    ("instruction", "clause", "dst", "src", "fstatus", "expected"),
    [
        # Overflow and Tininess (U-260): 2^-126 (1 + 2^-23) - 2^-126 is the exact subnormal 2^-149. With UF_EN 1
        # (0x0002) it generates UF and raises FLOATING_POINT_EXCEPTION; F2 and FFLAGS keep their values.
        (
            "fsub",
            "FSUB_FORM0",
            "0x00800001",
            "0x00800000",
            "0x0002",
            "(FLOATING_POINT_EXCEPTION, 0x0000000000800001, 0x0000)",
        ),
        # With UF_EN 0 the exact tiny result generates no cause.
        ("fsub", "FSUB_FORM0", "0x00800001", "0x00800000", "0x0000", "(SINGLE_STEP, 0x0000000000000001, 0x0000)"),
        # The exact subnormal remainder 2^-149 underflows with UF_EN 1.
        (
            "frem",
            "FREM_FORM1",
            "0x00800001",
            "0x00800000",
            "0x0002",
            "(FLOATING_POINT_EXCEPTION, 0x0000000000800001, 0x0000)",
        ),
        # A subnormal dst remainder +infinity is dst itself, exact, and underflows with UF_EN 1 (IEEE 754 6.1).
        (
            "frem",
            "FREM_FORM1",
            "0x00000001",
            "0x7F800000",
            "0x0002",
            "(FLOATING_POINT_EXCEPTION, 0x0000000000000001, 0x0000)",
        ),
        ("frem", "FREM_FORM1", "0x00000001", "0x7F800000", "0x0000", "(SINGLE_STEP, 0x0000000000000001, 0x0000)"),
        # FMIN selects the subnormal operand and computes no result: no UF with UF_EN 1.
        ("fmin", "FMIN_FORM0", "0x00000001", "0x3F800000", "0x0002", "(SINGLE_STEP, 0x0000000000000001, 0x0000)"),
    ],
)
def test_an_exact_tiny_result_underflows_only_while_uf_en_is_1(
    shared_tree: Any, instruction: str, clause: str, dst: str, src: str, fstatus: str, expected: str
) -> None:
    tree = shared_tree([instruction])
    assert tree.evaluate(_src_dst(clause, _s(dst), _s(src), fstatus), "scenario()") == expected


# Leaves of the PAGED mapping of 0x800000: AM read-write and read-only, with U.
_WRITABLE = "0x000000000080002D"
_READ_ONLY = "0x0000000000800021"
_MEMORY_DST = "Memory(implicit_location(ref DS, 0x0000000000812340))"


# A call of each floating-point instruction that can write a memory dst, with a source that generates causes, and the
# FFLAGS value of the causes. NX is bit 0, OF bit 2 and NV bit 4.
_MEMORY_DST_CALLS = [
    # The square root of S 2.0 is inexact: NX.
    ("fsqrt", f"FSQRT(32, FLOAT(ref F1), {_MEMORY_DST})", "0x0001"),
    # S 65520 converts to H +infinity: OF and NX.
    ("fcvts", f"FCVTS_TO_FLOAT(16, FLOAT(ref F2), {_MEMORY_DST})", "0x0005"),
    ("fcvth", f"FCVTH_FROM_FLOAT(32, FLOAT(ref F2), {_MEMORY_DST})", "0x0005"),
    # S 1.5, D 1.5 and H 1.5 truncate to the B integer 1: NX.
    ("fcvts", f"FCVTS_TO_INTEGER(8, FLOAT(ref F3), {_MEMORY_DST})", "0x0001"),
    ("fcvtd", f"FCVTD_TO_INTEGER(8, FLOAT(ref F4), {_MEMORY_DST})", "0x0001"),
    ("fcvtud", f"FCVTUD_TO_INTEGER(8, FLOAT(ref F4), {_MEMORY_DST})", "0x0001"),
    ("fcvtuh", f"FCVTUH_TO_INTEGER(8, FLOAT(ref F5), {_MEMORY_DST})", "0x0001"),
    ("fcvtus", f"FCVTUS_TO_INTEGER(8, FLOAT(ref F3), {_MEMORY_DST})", "0x0001"),
    # S 1.5 rounds to the integral 2.0 in NEAREST_EVEN: NX.
    ("fint", f"FINT(32, FLOAT(ref F3), {_MEMORY_DST})", "0x0001"),
    # The signaling NaN S 0x7F800001 generates NV.
    *(
        (member.lower(), f"{member}(32, FLOAT(ref F6), {_MEMORY_DST})", "0x0010")
        for member in ["FCEIL", "FFLOOR", "FROUND", "FTRUNC"]
    ),
]


@pytest.mark.parametrize(("member", "call", "flags"), _MEMORY_DST_CALLS)
@pytest.mark.parametrize("leaf", [_WRITABLE, _READ_ONLY])
def test_a_floating_point_result_writes_fflags_only_after_its_store(
    shared_tree: Any, member: str, call: str, flags: str, leaf: str
) -> None:
    # Effective Address: a fault before the commit leaves the registers and memory unchanged. A store that its page
    # does not allow raises PAGE_PERMISSION_VIOLATION, and FFLAGS keeps its value; an allowed store writes the flags.
    tree = shared_tree([member])
    scenario = (
        PAGED
        + f"""
        val scenario : unit -> (event, bits(16), bool)
        function scenario() = {{
          paged({leaf});
          {FP_STATE}
          F1 = 0x0000000040000000;
          F2 = 0x00000000477FF000;
          F3 = 0x000000003FC00000;
          F4 = 0x3FF8000000000000;
          F5 = 0x0000000000003E00;
          F6 = 0x000000007F800001;
          let raised : event = try {{ {call}; SINGLE_STEP }} catch {{ Event(found, _) => found }};
          (raised, FFLAGS.bits, emulator_read(64, 0x0000000000812340, 8) == 0x0102030405060708)
        }}
    """
    )
    expected = f"(SINGLE_STEP, {flags}, false)" if leaf == _WRITABLE else "(PAGE_PERMISSION_VIOLATION, 0x0000, true)"
    assert tree.evaluate(scenario, "scenario()") == expected


def test_the_immediate_causes_of_an_instruction_that_an_event_stops_do_not_stay(shared_tree: Any) -> None:
    # The immdf 0.1 bound converts inexactly to S; the hi bound at the absolute address 0x2000 raises
    # SEGMENT_BOUNDS_VIOLATION because DS covers no offset. The NX of the conversion does not stay for a later
    # operation.
    tree = shared_tree(["fbndii"])
    setup = (
        "FSTATUS = Mk_FSTATUS_value(0x0000); F1 = 0x000000003F800000; DS = Mk_SEGMENT_value(sail_zeros(64));"
        f" let lo = FEA_decode({IMMDF}, sail_zeros(16), 0x3FB999999999999A);"
        " let hi = FEA_decode(0b0011010, sail_zeros(16), 0x0000000000002000);"
    )
    nx = "if fp_operand_causes.NX then 0x0000000000000001 else 0x0000000000000000"
    scenario = _execute("FBNDII_FORM2", "size = 32, lo = lo, value = ref F1, hi = hi", setup, nx)
    assert tree.evaluate(scenario, "scenario()") == "(SEGMENT_BOUNDS_VIOLATION, 0x0000000000000000, 0x0000)"
