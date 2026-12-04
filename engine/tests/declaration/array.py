"""Unit tests for `array:` declaration expansion (`{n}`, `{n+K}`, `{n-K}`)."""

from __future__ import annotations

import pytest

from bedrock.declaration.array import expand_array
from bedrock.declaration.error import LoadError


def test_expand_array_scalar_and_string_substitutions() -> None:
    raw = {
        "name": "GS{n}",
        "array": {"n": {"start": 0, "end": 2}},
        "description": "Segment register {n} at slot {n+3} and prev {n-1}.",
        "encoding": "{n+3}",
        "offset": "{n-1}",
    }
    expanded = expand_array(raw, "isa/registers/gsn/register.yaml")
    assert len(expanded) == 3
    assert expanded[0] == {
        "name": "GS0",
        "description": "Segment register 0 at slot 3 and prev -1.",
        "encoding": 3,
        "offset": -1,
    }
    assert expanded[2]["name"] == "GS2"
    assert expanded[2]["encoding"] == 5


def test_expand_array_rejects_unknown_variable() -> None:
    raw = {"name": "R{m}", "array": {"n": {"start": 0, "end": 1}}}
    with pytest.raises(LoadError, match="unknown array variable"):
        expand_array(raw, "isa/registers/rn/register.yaml")
