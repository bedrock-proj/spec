"""The Sail model of the FPTRANSA instructions: the special values of each accuracy contract, the implementation's
result inside its domain, and the causes of both.

The values are S encodings. FFLAGS bits: NV 0x10, DZ 0x08, OF 0x04, UF 0x02, NX 0x01. FSTATUS bits: NX_EN 0x0001,
DZ_EN 0x0008, RM TOWARD_ZERO 0x0020, FTZ 0x0080, DAZ 0x0100.
"""

from __future__ import annotations

from typing import Any

import pytest

FP_STATE = """
          FSTATUS = Mk_FSTATUS_value({fstatus});
          FFLAGS = Mk_FFLAGS_value(0x0000);
          FP_STATE_MODIFIED = 0b0;
"""

POSITIVE_ZERO = "0x00000000"
NEGATIVE_ZERO = "0x80000000"
ONE = "0x3F800000"
MINUS_ONE = "0xBF800000"
POSITIVE_INFINITY = "0x7F800000"
NEGATIVE_INFINITY = "0xFF800000"
DEFAULT_NAN = "0x7FC00000"
LARGEST = "0x7F7FFFFF"


def _execute(instruction: str, src: str, results: list[tuple[int, str]], fstatus: str) -> str:
    """A scenario that executes <instruction>.S F1, F2 with the implementation's results and gives the event or
    SINGLE_STEP, the low 32 bits of F2 and FFLAGS.
    """
    listed = ", ".join(f"({contract}, 0x00000000{result[2:]})" for contract, result in results)
    return f"""
        val scenario : unit -> (event, bits(32), bits(16))
        function scenario() = {{
          {FP_STATE.format(fstatus=fstatus)}
          fptransa_results = [|{listed}|];
          F1 = 0x00000000{src[2:]};
          F2 = sail_zeros(64);
          let raised : event = try {{ {instruction}(32, FLOAT(ref F1), FLOAT(ref F2)); SINGLE_STEP }} catch {{
            Event(found, _) => found
          }};
          (raised, F2[31 .. 0], FFLAGS.bits)
        }}
    """


def _run(shared_tree: Any, instruction: str, src: str, results: list[tuple[int, str]], fstatus: str) -> str:
    tree = shared_tree([instruction.lower()])
    return tree.evaluate(_execute(instruction, src, results, fstatus), "scenario()")


def _step(result: str, fflags: str) -> str:
    return f"(SINGLE_STEP, {result}, {fflags})"


@pytest.mark.parametrize(
    ("instruction", "src", "fstatus", "expected"),
    [
        # A signaling NaN source gives itself quieted and NV (NaN Results section).
        ("FETOXA", "0x7F800001", "0x0000", _step("0x7FC00001", "0x0010")),
        # FCOSA: a magnitude above pi/4 gives the default NaN and NV; a zero gives +1 exactly.
        ("FCOSA", "0x3F4CCCCD", "0x0000", _step(DEFAULT_NAN, "0x0010")),
        ("FCOSA", NEGATIVE_ZERO, "0x0000", _step(ONE, "0x0000")),
        # With FSTATUS.DAZ 1, a subnormal source is a zero.
        ("FCOSA", "0x00000001", "0x0100", _step(ONE, "0x0000")),
        # FTANA: an infinity gives the default NaN and NV; a zero gives itself.
        ("FTANA", POSITIVE_INFINITY, "0x0000", _step(DEFAULT_NAN, "0x0010")),
        ("FTANA", NEGATIVE_ZERO, "0x0000", _step(NEGATIVE_ZERO, "0x0000")),
        # FASINA: a magnitude above 1 (1.1) gives the default NaN and NV; a zero gives itself.
        ("FASINA", "0x3F8CCCCD", "0x0000", _step(DEFAULT_NAN, "0x0010")),
        ("FASINA", NEGATIVE_ZERO, "0x0000", _step(NEGATIVE_ZERO, "0x0000")),
        # FACOSA: +1 gives +0 exactly; an infinity gives the default NaN and NV.
        ("FACOSA", ONE, "0x0000", _step(POSITIVE_ZERO, "0x0000")),
        ("FACOSA", NEGATIVE_INFINITY, "0x0000", _step(DEFAULT_NAN, "0x0010")),
        # FATANA: a zero gives itself.
        ("FATANA", NEGATIVE_ZERO, "0x0000", _step(NEGATIVE_ZERO, "0x0000")),
        # FSINHA: an infinity or a zero gives itself.
        ("FSINHA", NEGATIVE_INFINITY, "0x0000", _step(NEGATIVE_INFINITY, "0x0000")),
        ("FSINHA", NEGATIVE_ZERO, "0x0000", _step(NEGATIVE_ZERO, "0x0000")),
        # FCOSHA: an infinity gives +infinity; a zero gives +1.
        ("FCOSHA", NEGATIVE_INFINITY, "0x0000", _step(POSITIVE_INFINITY, "0x0000")),
        ("FCOSHA", NEGATIVE_ZERO, "0x0000", _step(ONE, "0x0000")),
        # FTANHA: an infinity gives 1 with its sign; a zero gives itself.
        ("FTANHA", NEGATIVE_INFINITY, "0x0000", _step(MINUS_ONE, "0x0000")),
        ("FTANHA", POSITIVE_INFINITY, "0x0000", _step(ONE, "0x0000")),
        ("FTANHA", NEGATIVE_ZERO, "0x0000", _step(NEGATIVE_ZERO, "0x0000")),
        # FATANHA: +1 and -1 give the infinity of their sign and DZ; a magnitude above 1 gives the default NaN and NV.
        ("FATANHA", ONE, "0x0000", _step(POSITIVE_INFINITY, "0x0008")),
        ("FATANHA", MINUS_ONE, "0x0000", _step(NEGATIVE_INFINITY, "0x0008")),
        ("FATANHA", "0xBF8CCCCD", "0x0000", _step(DEFAULT_NAN, "0x0010")),
        ("FATANHA", NEGATIVE_ZERO, "0x0000", _step(NEGATIVE_ZERO, "0x0000")),
        # With FSTATUS.DZ_EN 1, the DZ of FATANHA raises FLOATING_POINT_EXCEPTION and F2 and FFLAGS keep their values.
        ("FATANHA", ONE, "0x0008", f"(FLOATING_POINT_EXCEPTION, {POSITIVE_ZERO}, 0x0000)"),
        # FETOXA: +infinity gives +infinity, -infinity gives +0, a zero gives +1.
        ("FETOXA", POSITIVE_INFINITY, "0x0000", _step(POSITIVE_INFINITY, "0x0000")),
        ("FETOXA", NEGATIVE_INFINITY, "0x0000", _step(POSITIVE_ZERO, "0x0000")),
        ("FETOXA", NEGATIVE_ZERO, "0x0000", _step(ONE, "0x0000")),
        # FETOXM1A: -infinity gives -1; a zero gives itself.
        ("FETOXM1A", NEGATIVE_INFINITY, "0x0000", _step(MINUS_ONE, "0x0000")),
        ("FETOXM1A", POSITIVE_INFINITY, "0x0000", _step(POSITIVE_INFINITY, "0x0000")),
        ("FETOXM1A", NEGATIVE_ZERO, "0x0000", _step(NEGATIVE_ZERO, "0x0000")),
        # FTWOTOXA and FTENTOXA: -infinity gives +0, a zero gives +1.
        ("FTWOTOXA", NEGATIVE_INFINITY, "0x0000", _step(POSITIVE_ZERO, "0x0000")),
        ("FTWOTOXA", NEGATIVE_ZERO, "0x0000", _step(ONE, "0x0000")),
        ("FTENTOXA", NEGATIVE_INFINITY, "0x0000", _step(POSITIVE_ZERO, "0x0000")),
        ("FTENTOXA", POSITIVE_ZERO, "0x0000", _step(ONE, "0x0000")),
        # The logarithms: a zero of either sign gives -infinity and DZ; a negative source gives the default NaN and
        # NV; +infinity gives +infinity; +1 gives +0.
        ("FLOGNA", NEGATIVE_ZERO, "0x0000", _step(NEGATIVE_INFINITY, "0x0008")),
        ("FLOGNA", MINUS_ONE, "0x0000", _step(DEFAULT_NAN, "0x0010")),
        ("FLOGNA", POSITIVE_INFINITY, "0x0000", _step(POSITIVE_INFINITY, "0x0000")),
        ("FLOGNA", ONE, "0x0000", _step(POSITIVE_ZERO, "0x0000")),
        ("FLOG2A", POSITIVE_ZERO, "0x0000", _step(NEGATIVE_INFINITY, "0x0008")),
        ("FLOG2A", NEGATIVE_INFINITY, "0x0000", _step(DEFAULT_NAN, "0x0010")),
        ("FLOG10A", ONE, "0x0000", _step(POSITIVE_ZERO, "0x0000")),
        ("FLOG10A", "0xC0000000", "0x0000", _step(DEFAULT_NAN, "0x0010")),
        # FLOGNP1A: -1 gives -infinity and DZ; below -1 (-1.5, -infinity) the default NaN and NV; a zero gives itself.
        ("FLOGNP1A", MINUS_ONE, "0x0000", _step(NEGATIVE_INFINITY, "0x0008")),
        ("FLOGNP1A", "0xBFC00000", "0x0000", _step(DEFAULT_NAN, "0x0010")),
        ("FLOGNP1A", NEGATIVE_INFINITY, "0x0000", _step(DEFAULT_NAN, "0x0010")),
        ("FLOGNP1A", POSITIVE_INFINITY, "0x0000", _step(POSITIVE_INFINITY, "0x0000")),
        ("FLOGNP1A", NEGATIVE_ZERO, "0x0000", _step(NEGATIVE_ZERO, "0x0000")),
    ],
)
def test_a_special_value_of_the_contract_does_not_use_the_implementation(
    shared_tree: Any, instruction: str, src: str, fstatus: str, expected: str
) -> None:
    # The scenario gives no implementation result, so a use of it would stop the model.
    assert _run(shared_tree, instruction, src, [], fstatus) == expected


@pytest.mark.parametrize(
    ("instruction", "contract", "src", "result"),
    [
        # Inside the domain, the result is the implementation's, and it is not the exact value of the reference
        # function, so NX. Each result is the S value nearest to the reference value.
        ("FCOSA", 2, "0x3F000000", "0x3F60A940"),  # cos(0.5)
        ("FTANA", 3, "0x3F000000", "0x3F0BDA7B"),  # tan(0.5)
        ("FASINA", 5, "0x3F000000", "0x3F060A92"),  # asin(0.5)
        ("FACOSA", 6, MINUS_ONE, "0x40490FDB"),  # acos(-1) = pi
        ("FATANA", 7, POSITIVE_INFINITY, "0x3FC90FDB"),  # atan(+infinity) = pi/2 is in the domain
        ("FSINHA", 8, "0x3F000000", "0x3F056DBB"),  # sinh(0.5)
        ("FCOSHA", 9, "0x3F000000", "0x3F906A7A"),  # cosh(0.5)
        ("FTANHA", 10, "0x3F000000", "0x3EEC9A9F"),  # tanh(0.5)
        ("FATANHA", 11, "0x3F000000", "0x3F0C9F54"),  # atanh(0.5)
        ("FETOXA", 12, ONE, "0x402DF854"),  # e
        ("FETOXM1A", 13, ONE, "0x3FDBF0A9"),  # e - 1
        ("FTWOTOXA", 14, "0x3F000000", "0x3FB504F3"),  # 2^0.5
        ("FTENTOXA", 15, MINUS_ONE, "0x3DCCCCCD"),  # 10^-1 is not an S value
        ("FLOGNA", 16, "0x40000000", "0x3F317218"),  # ln(2)
        ("FLOGNP1A", 17, ONE, "0x3F317218"),  # ln(1 + 1)
        ("FLOG2A", 18, "0x40400000", "0x3FCAE00D"),  # log2(3)
        ("FLOG10A", 19, "0x40000000", "0x3E9A209B"),  # log10(2)
    ],
)
def test_inside_the_domain_the_result_is_the_implementations(
    shared_tree: Any, instruction: str, contract: int, src: str, result: str
) -> None:
    assert _run(shared_tree, instruction, src, [(contract, result)], "0x0000") == _step(result, "0x0001")


@pytest.mark.parametrize(
    ("instruction", "contract", "src", "result", "expected"),
    [
        # 2^3, 10^2, log2(8) and log10(100) are S values. A result equal to the reference value is exact: no NX.
        ("FTWOTOXA", 14, "0x40400000", "0x41000000", _step("0x41000000", "0x0000")),
        ("FTENTOXA", 15, "0x40000000", "0x42C80000", _step("0x42C80000", "0x0000")),
        ("FLOG2A", 18, "0x41000000", "0x40400000", _step("0x40400000", "0x0000")),
        ("FLOG10A", 19, "0x42C80000", "0x40000000", _step("0x40000000", "0x0000")),
        # A result 1 ULP from 2^3 is not the reference value: NX.
        ("FTWOTOXA", 14, "0x40400000", "0x41000001", _step("0x41000001", "0x0001")),
        # 2^-130 is the subnormal 0x00080000: exact, so no UF or NX.
        ("FTWOTOXA", 14, "0xC3020000", "0x00080000", _step("0x00080000", "0x0000")),
    ],
)
def test_a_result_equal_to_a_rational_reference_value_is_exact(
    shared_tree: Any, instruction: str, contract: int, src: str, result: str, expected: str
) -> None:
    assert _run(shared_tree, instruction, src, [(contract, result)], "0x0000") == expected


def test_ftz_replaces_an_exact_tiny_result_with_zero(shared_tree: Any) -> None:
    # With FSTATUS.FTZ 1, the exact tiny 2^-130 becomes +0 and generates UF and NX.
    result = _run(shared_tree, "FTWOTOXA", "0xC3020000", [(14, "0x00080000")], "0x0080")
    assert result == _step(POSITIVE_ZERO, "0x0003")


def test_an_enabled_uf_raises_on_an_exact_tiny_result(shared_tree: Any) -> None:
    # U-260: with UF_EN 1 (0x0002), the exact tiny 2^-130 generates UF and raises FLOATING_POINT_EXCEPTION; F2 and
    # FFLAGS keep their values.
    result = _run(shared_tree, "FTWOTOXA", "0xC3020000", [(14, "0x00080000")], "0x0002")
    assert result == "(FLOATING_POINT_EXCEPTION, 0x00000000, 0x0000)"


@pytest.mark.parametrize(
    ("instruction", "contract", "src", "fstatus", "expected"),
    [
        # An implementation result of an infinity means that the result overflows: the Rounding rules give the
        # infinity in NEAREST_EVEN and the largest finite value in TOWARD_ZERO, with OF and NX.
        ("FETOXA", 12, "0x42C80000", "0x0000", _step(POSITIVE_INFINITY, "0x0005")),
        ("FETOXA", 12, "0x42C80000", "0x0020", _step(LARGEST, "0x0005")),
        ("FCOSHA", 9, "0xC2C80000", "0x0000", _step(POSITIVE_INFINITY, "0x0005")),
        ("FTWOTOXA", 14, "0x43800000", "0x0000", _step(POSITIVE_INFINITY, "0x0005")),
    ],
)
def test_an_overflowing_result_follows_the_rounding_rules(
    shared_tree: Any, instruction: str, contract: int, src: str, fstatus: str, expected: str
) -> None:
    assert _run(shared_tree, instruction, src, [(contract, POSITIVE_INFINITY)], fstatus) == expected


def test_fsinha_overflows_with_the_sign_of_its_source(shared_tree: Any) -> None:
    result = _run(shared_tree, "FSINHA", "0xC2C80000", [(8, NEGATIVE_INFINITY)], "0x0000")
    assert result == _step(NEGATIVE_INFINITY, "0x0005")


def _sincos(src: str, results: list[str], fstatus: str) -> str:
    """A scenario that executes FSINCOSA.S F1, F2, F3 and gives the event or SINGLE_STEP, F2, F3 and FFLAGS."""
    listed = ", ".join(f"(4, 0x00000000{result[2:]})" for result in results)
    return f"""
        val scenario : unit -> (event, bits(32), bits(32), bits(16))
        function scenario() = {{
          {FP_STATE.format(fstatus=fstatus)}
          fptransa_results = [|{listed}|];
          F1 = 0x00000000{src[2:]};
          F2 = sail_zeros(64);
          F3 = sail_zeros(64);
          let raised : event = try {{
            FSINCOSA(32, FLOAT(ref F1), FLOAT(ref F2), FLOAT(ref F3));
            SINGLE_STEP
          }} catch {{ Event(found, _) => found }};
          (raised, F2[31 .. 0], F3[31 .. 0], FFLAGS.bits)
        }}
    """


@pytest.mark.parametrize(
    ("src", "results", "fstatus", "expected"),
    [
        # A zero source: the sine is the source and the cosine is +1, exactly.
        (NEGATIVE_ZERO, [], "0x0000", f"(SINGLE_STEP, {NEGATIVE_ZERO}, {ONE}, 0x0000)"),
        # An infinity: both results are the default NaN, and NV.
        (POSITIVE_INFINITY, [], "0x0000", f"(SINGLE_STEP, {DEFAULT_NAN}, {DEFAULT_NAN}, 0x0010)"),
        # Inside the domain: the two results of the implementation for contract 4, and NX.
        ("0x3F000000", ["0x3EF57744", "0x3F60A940"], "0x0000", "(SINGLE_STEP, 0x3EF57744, 0x3F60A940, 0x0001)"),
        # With FSTATUS.NX_EN 1, the causes of both results raise FLOATING_POINT_EXCEPTION before either write.
        (
            "0x3F000000",
            ["0x3EF57744", "0x3F60A940"],
            "0x0001",
            f"(FLOATING_POINT_EXCEPTION, {POSITIVE_ZERO}, {POSITIVE_ZERO}, 0x0000)",
        ),
    ],
)
def test_fsincosa_writes_both_results_after_testing_their_causes_together(
    shared_tree: Any, src: str, results: list[str], fstatus: str, expected: str
) -> None:
    tree = shared_tree(["fsincosa"])
    assert tree.evaluate(_sincos(src, results, fstatus), "scenario()") == expected


@pytest.mark.parametrize(
    ("instruction", "contract", "src", "result"),
    [
        # e^x is nondecreasing with e^0 = 1, so the result for 2^-127 is at least 1; 0x3F7FFFFF is below 1.
        ("FETOXA", 12, "0x00400000", "0x3F7FFFFF"),
        # cosh is at least 1.
        ("FCOSHA", 9, "0x3F000000", "0x3F7FFFFF"),
        # A finite arctan result is at most pi/2: 0x3FC90FDB is the least S value above pi/2, and 0x3FC90FDC is beyond.
        ("FATANA", 7, POSITIVE_INFINITY, "0x3FC90FDC"),
        # sin is increasing with sin(0) = 0, so the result for 0.5 is not negative.
        ("FSINA", 1, "0x3F000000", "0xBEF57744"),
    ],
)
def test_a_result_outside_the_properties_of_its_contract_is_rejected(
    shared_tree: Any, instruction: str, contract: int, src: str, result: str
) -> None:
    # implementation-defined-values: the properties that one source and its result show.
    with pytest.raises(AssertionError, match="properties of its contract"):
        _run(shared_tree, instruction, src, [(contract, result)], "0x0000")
