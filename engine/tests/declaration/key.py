"""Unit tests for Name, Number, Pattern, BitRange, Slot, and KeySpace."""

from __future__ import annotations

import pytest

from bedrock.declaration.error import LoadError
from bedrock.declaration.key import KeySpace
from bedrock.declaration.key.bit_range import BitRange
from bedrock.declaration.key.name import Name
from bedrock.declaration.key.number import Number
from bedrock.declaration.key.pattern import Pattern
from bedrock.declaration.key.slot import Slot
from bedrock.declaration.path import Path


def test_name_and_number_keys() -> None:
    space: KeySpace[Number] = KeySpace("selectors")
    space.add(Number(0, 3, width=4), Path.parse("isa/A"))
    space.add(Number(4, width=4), Path.parse("isa/B"))
    with pytest.raises(LoadError, match="overlaps"):
        space.add(Number(3, 5, width=4), Path.parse("isa/C"))

    with pytest.raises(ValueError, match="fit in 4 bits"):
        Number(16, width=4)

    names: KeySpace[Name] = KeySpace("names")
    names.add(Name("R0"), Path.parse("isa/R0"))
    with pytest.raises(LoadError):
        names.add(Name("R0"), Path.parse("isa/R1"))


def test_pattern_runs_mask_and_overlap() -> None:
    pat = Pattern("01zz_ssAA")
    assert pat.width == 9
    assert pat.letters == frozenset({"z", "s", "A"})
    assert pat.single_run("z") == BitRange(msb=6, lsb=5)
    assert pat.single_run("s") == BitRange(msb=3, lsb=2)
    assert pat.single_run("A") == BitRange(msb=1, lsb=0)
    assert pat.fixed_mask_and_value() == (0b110000000, 0b010000000)

    assert Pattern("01zz").overlaps(Pattern("0110"))
    assert not Pattern("01zz").overlaps(Pattern("1100"))
    assert Pattern("11LLLL").with_value("L", 2) == Pattern("110010")
    assert pat.values_in(BitRange(msb=8, lsb=7)) == frozenset({0b01})
    assert pat.values_in(BitRange(msb=6, lsb=5)) == frozenset({0, 1, 2, 3})
    assert Pattern("1c_0x").values_in(BitRange(msb=4, lsb=3)) == frozenset({2, 3})

    with pytest.raises(ValueError, match="does not fit"):
        Pattern("11LL").with_value("L", 4)

    split = Pattern("a0a")
    assert len(split.runs("a")) == 2
    with pytest.raises(LoadError):
        split.single_run("a")


def test_bit_range_and_slot_keys() -> None:
    r1 = BitRange(msb=7, lsb=4)
    r2 = BitRange(msb=3, lsb=0)
    assert r1.width == 4
    assert not r1.overlaps(r2)
    assert r1.overlaps(BitRange(msb=4, lsb=4))
    r1.check_within(8)
    with pytest.raises(LoadError):
        r1.check_within(7)

    slots: KeySpace[Slot] = KeySpace("frame")
    slots.add(Slot(0, 2), Path.parse("isa/A"))
    slots.add(Slot(2, 1), Path.parse("isa/B"))
    with pytest.raises(LoadError):
        slots.add(Slot(1, 1), Path.parse("isa/C"))
