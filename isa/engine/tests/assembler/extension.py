"""Unit tests for the contract of an extension's part of the assembler (`bedrock.assembler.extension`)."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Literal

import pytest

from bedrock.assembler.extension import ExtensionSpellings, OperandSpelling, SpellContext, Spelled, Writing
from bedrock.declaration.error import LoadError
from bedrock.instruction.operand import Operand


class _Probe(Operand):
    kind: Literal["probe"] = "probe"


class _NarrowerProbe(_Probe):
    pass


class _ProbeSpelling(OperandSpelling[_Probe]):
    operand_type = _Probe

    def spelled(self, operand: _Probe, writing: Writing, host: SpellContext) -> Sequence[Spelled]:
        return []


class _OtherProbeSpelling(_ProbeSpelling):
    pass


def test_a_spelling_takes_the_types_that_extend_its_type() -> None:
    spelling = _ProbeSpelling()
    found = ExtensionSpellings.taking([spelling])
    assert found.operand(_NarrowerProbe(name="probe")) is spelling


def test_two_spellings_of_one_type_are_an_error() -> None:
    with pytest.raises(LoadError, match="_ProbeSpelling and _OtherProbeSpelling both spell _Probe"):
        ExtensionSpellings.taking([_ProbeSpelling(), _OtherProbeSpelling()])
