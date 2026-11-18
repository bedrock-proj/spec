"""uncovered: the bit strings of a domain that no pattern matches."""

from __future__ import annotations

from bedrock.bits import BitPattern
from bedrock.key.pattern import Pattern, uncovered
from bedrock.key.scope import KeyScope


def pattern(bits: str, **allowed: set[int]) -> Pattern[KeyScope]:
    return Pattern(BitPattern.parse(bits), {letter: frozenset(values) for letter, values in allowed.items()})


ANY = pattern("aaa")


def test_fixed_bits_leave_the_other_half_uncovered() -> None:
    assert uncovered([pattern("0bb")], ANY) == ["1xx"]


def test_values_a_field_leaves_out_are_uncovered() -> None:
    assert uncovered([pattern("1bb", b={0, 1, 2})], ANY) == ["0xx", "111"]


def test_a_field_that_takes_every_value_does_not_split_a_string() -> None:
    assert uncovered([pattern("bcc", b={0, 1}, c={0, 1, 2})], ANY) == ["x11"]


def test_strings_outside_the_domain_are_left_out() -> None:
    domain = pattern("ccx", c={0, 1, 2})
    assert uncovered([pattern("0xx")], domain) == ["10x"]


def test_a_reserved_bit_takes_every_value() -> None:
    assert uncovered([pattern("1_b")], ANY) == ["0xx"]
