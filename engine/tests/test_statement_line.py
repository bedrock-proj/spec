"""The values a place of a source line takes, and whether boxes of lines cover another (Instruction Statements)."""

from __future__ import annotations

from bedrock.statement.line import uncovered
from bedrock.statement.value import Integers, Names, Unknown, field_integers


def test_signed_immediate_at_its_own_width_takes_both_spellings_of_a_value() -> None:
    values = field_integers(16, signed=True, width=16, values=None, unknown=False)
    assert -8 in values
    assert 0xFFF8 in values


def test_signed_immediate_at_a_wider_width_takes_only_the_negative_spelling() -> None:
    values = field_integers(16, signed=True, width=64, values=None, unknown=False)
    assert -8 in values
    assert 0xFFF8 not in values


def test_eight_bit_signed_immediate_does_not_take_255_at_width_64() -> None:
    # ADD.Q 255, [R1]: imm8s gives -1 at width 64, so the value takes imm16s.
    assert 255 not in field_integers(8, signed=True, width=64, values=None, unknown=False)
    assert 255 in field_integers(16, signed=True, width=64, values=None, unknown=False)


def test_immediate_without_a_width_takes_the_range_of_its_bits() -> None:
    unsigned = field_integers(4, signed=False, width=None, values=None, unknown=False)
    signed = field_integers(4, signed=True, width=None, values=None, unknown=False)
    assert (0 in unsigned, 15 in unsigned, 16 in unsigned, -1 in unsigned) == (True, True, False, False)
    assert (-8 in signed, 7 in signed, 8 in signed, 15 in signed) == (True, True, False, False)


def test_allowed_field_values_narrow_the_values() -> None:
    values = field_integers(4, signed=False, width=None, values=frozenset({2, 3, 9}), unknown=False)
    assert [value for value in range(-2, 18) if value in values] == [2, 3, 9]


def test_only_a_payload_takes_an_unknown_value() -> None:
    payload = field_integers(32, signed=True, width=64, values=None, unknown=True)
    field = field_integers(8, signed=True, width=64, values=None, unknown=False)
    assert payload.unknown == {Unknown(32)}
    assert not (payload & field).unknown


def test_two_covers_together_take_a_piece_neither_takes_alone() -> None:
    piece = (Names(frozenset({"R1", "R2"})), Integers.of([(0, 99)]))
    covers = [
        (Names(frozenset({"R1"})), Integers.of([(0, 99)])),
        (Names(frozenset({"R1", "R2"})), Integers.of([(-5, 120)])),
    ]
    assert uncovered(piece, covers) is None


def test_part_no_cover_takes_is_returned() -> None:
    piece = (Names(frozenset({"R1", "R2"})), Integers.of([(0, 99)]))
    covers = [
        (Names(frozenset({"R1"})), Integers.of([(0, 99)])),
        (Names(frozenset({"R2"})), Integers.of([(0, 49)])),
    ]
    left = uncovered(piece, covers)
    assert left is not None
    names, values = left
    assert names == Names(frozenset({"R2"}))
    assert 50 in values and 49 not in values
