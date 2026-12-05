"""Unit tests for expression evaluation, value sets, and box cover splitting (U-280)."""

from __future__ import annotations

from bedrock.assembler.expression import Integers, Names, SymbolExpr, Unknown, eval_expression, field_integers
from bedrock.assembler.selection import uncovered
from bedrock.assembler.statement import ExpressionSyntax, read_statement


def test_signed_immediate_width_rules() -> None:
    narrow = field_integers(16, signed=True, width=16, values=None, unknown=False)
    assert -8 in narrow
    assert 0xFFF8 in narrow

    wide = field_integers(16, signed=True, width=64, values=None, unknown=False)
    assert -8 in wide
    assert 0xFFF8 not in wide

    assert 255 not in field_integers(8, signed=True, width=64, values=None, unknown=False)
    assert 255 in field_integers(16, signed=True, width=64, values=None, unknown=False)


def test_unbounded_and_constrained_integer_sets() -> None:
    unsigned = field_integers(4, signed=False, width=None, values=None, unknown=False)
    signed = field_integers(4, signed=True, width=None, values=None, unknown=False)
    assert (0 in unsigned, 15 in unsigned, 16 in unsigned, -1 in unsigned) == (True, True, False, False)
    assert (-8 in signed, 7 in signed, 8 in signed, 15 in signed) == (True, True, False, False)

    allowed = field_integers(4, signed=False, width=None, values=frozenset({2, 3, 9}), unknown=False)
    assert [v for v in range(-2, 18) if v in allowed] == [2, 3, 9]

    known = Integers.known()
    assert 1 << 200 in known
    assert -(1 << 200) in known
    without_zero = known - Integers.point(0)
    assert 0 not in without_zero and 1 in without_zero and -1 in without_zero

    payload = field_integers(32, signed=True, width=64, values=None, unknown=True)
    field_only = field_integers(8, signed=True, width=64, values=None, unknown=False)
    assert payload.unknown == {Unknown(32)}
    assert not (payload & field_only).unknown


def test_uncovered_box_splitting() -> None:
    piece = (Names(frozenset({"R1", "R2"})), Integers.of([(0, 99)]))
    full_cover = [
        (Names(frozenset({"R1"})), Integers.of([(0, 99)])),
        (Names(frozenset({"R1", "R2"})), Integers.of([(-5, 120)])),
    ]
    assert uncovered(piece, full_cover) is None

    partial_cover = [
        (Names(frozenset({"R1"})), Integers.of([(0, 99)])),
        (Names(frozenset({"R2"})), Integers.of([(0, 49)])),
    ]
    left = uncovered(piece, partial_cover)
    assert left is not None
    names, values = left
    assert names == Names(frozenset({"R2"}))
    assert isinstance(values, Integers)
    assert 50 in values and 49 not in values


def test_eval_expression_registers_symbols_and_relative_targets() -> None:
    regs = frozenset({"R1", "SP"})
    sym_allowed = field_integers(32, signed=True, width=64, values=None, unknown=True)

    # Bare register is never treated as a symbol in expressions; backtick-quoted is.
    bare_reg = read_statement("ADD.Q R1, SP").operands[0]
    assert isinstance(bare_reg, ExpressionSyntax)
    assert eval_expression(bare_reg.tokens, regs, expected=sym_allowed, distance=None, address=0, widths=None) is None

    quoted_reg = read_statement("ADD.Q `R1`@abs32, SP").operands[0]
    assert isinstance(quoted_reg, ExpressionSyntax)
    sym = eval_expression(
        quoted_reg.tokens, regs, expected=sym_allowed, distance=None, address=0, widths={"`R1`@abs32": 32}
    )
    assert isinstance(sym, SymbolExpr) and sym.terms[0].name == "R1" and sym.terms[0].relocation == "abs32"

    # Relative target checks distance from instruction address.
    dist_limit = field_integers(8, signed=True, width=64, values=None, unknown=False)
    target_op = read_statement("JEQ 0x1010").operands[0]
    assert isinstance(target_op, ExpressionSyntax)
    assert (
        eval_expression(
            target_op.tokens, regs, expected=Integers.known(), distance=dist_limit, address=0x1000, widths=None
        )
        == 0x1010
    )
    assert (
        eval_expression(
            target_op.tokens, regs, expected=Integers.known(), distance=dist_limit, address=0x0000, widths=None
        )
        is None
    )
