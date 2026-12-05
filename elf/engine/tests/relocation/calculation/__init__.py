"""The calculation notation and vocabulary (U-147, elf-abi/relocations)."""

from __future__ import annotations

import pytest

from bedrock.elf.relocation.calculation import SignedTerm, parse
from bedrock.elf.relocation.calculation.term.call import Call
from bedrock.elf.relocation.calculation.term.value import Value
from bedrock.elf.relocation.calculation.term.zero import Zero


def test_place_relative_calculation() -> None:
    calculation = parse("plt(symbol) + addend - place")
    assert calculation.terms == (
        SignedTerm(False, Call("plt", (parse("symbol"),))),
        SignedTerm(False, Value("addend")),
        SignedTerm(True, Value("place")),
    )
    assert calculation.subtracts_place()
    assert not calculation.plain()


def test_plain_calculations() -> None:
    assert parse("symbol + addend").plain()
    assert parse("symbol + addend - place").plain()
    assert not parse("symbol + addend - section_base").plain()


def test_zero() -> None:
    assert parse("0").terms == (SignedTerm(False, Zero()),)


@pytest.mark.parametrize(
    ("text", "match"),
    [
        ("symbol + offset", "offset is not a value"),
        ("symbol * 2", r"only \+ and - join terms"),
        ("got(symbol, addend)", "got takes 1 arguments"),
        ("image_base(symbol)", "image_base is not a function"),
        ("got + addend", "got is not a value"),
        ("symbol + 1", "1 is not a term"),
        ("symbol +", "is not an expression"),
    ],
)
def test_what_the_notation_rejects(text: str, match: str) -> None:
    with pytest.raises(ValueError, match=match):
        parse(text)
