from __future__ import annotations

import pytest
from c_abi_tree import SPEC

from bedrock.c_abi.abi import CAbiSpec, load_c_abi
from bedrock.c_abi.document import renderer, tables
from bedrock.c_abi.preservation import Preservation
from bedrock.c_abi.returns import Returns
from bedrock.stack_record import StackRecord


@pytest.fixture(scope="module")
def spec() -> CAbiSpec:
    return load_c_abi(SPEC)


def test_preservation_table_shows_xs_as_preserved(spec: CAbiSpec) -> None:
    table = spec.registry.get("c/abi/PRESERVATION")
    assert isinstance(table, Preservation)
    text = tables.preservation(renderer(spec, SPEC), table, spec.registry)
    segment = next(line for line in text.splitlines() if line.strip().startswith("Segment registers"))
    volatile, preserved = segment.split("&")[1:3]
    assert r"\texttt{XS}" in preserved and r"\texttt{XS}" not in volatile
    assert r"\texttt{GS1}--\texttt{GS4}" in volatile


def test_general_registers_show_as_spans(spec: CAbiSpec) -> None:
    table = spec.registry.get("c/abi/PRESERVATION")
    assert isinstance(table, Preservation)
    text = tables.preservation(renderer(spec, SPEC), table, spec.registry)
    assert r"General registers & \texttt{R0}--\texttt{R7} & \texttt{R8}--\texttt{R15}\\" in text


def test_128_bit_integer_returns_in_r1_r0(spec: CAbiSpec) -> None:
    table = spec.registry.get("c/abi/RETURN")
    assert isinstance(table, Returns)
    assert r"128-bit integer & \texttt{R1}:\texttt{R0}\\" in tables.returns(renderer(spec, SPEC), table)


def test_callee_entry_after_call_has_padding(spec: CAbiSpec) -> None:
    record = spec.registry.get("isa/stack_records/NEAR_RETURN")
    assert isinstance(record, StackRecord)
    text = tables.callee_entry(renderer(spec, SPEC), record)
    assert r"\BedrockStackFrameSPSlot{SP}{\texttt{PC}}" in text
    assert r"\BedrockStackFramePayload{+8}{alignment padding}" in text
    assert r"\BedrockStackFrameSlot{+16}{first stack argument, if present}" in text


def test_callee_entry_after_pcall_has_no_padding(spec: CAbiSpec) -> None:
    record = spec.registry.get("isa/extensions/CFI/stack_records/PROTECTED_NEAR_RETURN")
    assert isinstance(record, StackRecord)
    text = tables.callee_entry(renderer(spec, SPEC), record)
    assert r"\BedrockStackFrameSlot{+8}{\texttt{PA}}" in text
    assert "alignment padding" not in text
    assert r"\BedrockStackFrameSlot{+16}{first stack argument, if present}" in text
