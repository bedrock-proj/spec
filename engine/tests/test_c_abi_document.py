"""The C ABI document as the generator writes it (without running LaTeX)."""

from __future__ import annotations

from pathlib import Path

import pytest
from conftest import CAbiTree, replace

from bedrock.c_abi.abi import CAbiSpec
from bedrock.c_abi.call_relocation import CallRelocations
from bedrock.c_abi.document import reference, renderer, tables
from bedrock.c_abi.preservation import Preservation
from bedrock.c_abi.returns import Returns
from bedrock.c_abi.stack import Stack
from bedrock.generator.document import write
from bedrock.stack_record import StackRecord


@pytest.fixture(scope="module")
def main_tex(c_abi_spec: CAbiSpec, spec_root: Path, tmp_path_factory: pytest.TempPathFactory) -> str:
    return write(
        reference(c_abi_spec, spec_root), renderer(c_abi_spec, spec_root), tmp_path_factory.mktemp("c-abi")
    ).read_text()


def test_title_and_chapter_order(c_abi_spec: CAbiSpec, spec_root: Path) -> None:
    document = reference(c_abi_spec, spec_root)
    chapters = [Path(files[0]).parent.name for files in document.chapters]
    assert document.title == "Bedrock C ABI"
    assert chapters[:5] == ["scope", "terminology", "data_model", "register_convention", "calling_convention"]


def test_scope_shades_the_language_abi_layer(main_tex: str) -> None:
    assert r"\BedrockAbiLayersDiagram{2}" in main_tex


def test_terminology_has_only_c_abi_terms(main_tex: str) -> None:
    assert r"\BedrockTerm{bedrock:c/abi/terms/COMPOUND_SCALABLE_VALUE}{compound scalable value}" in main_tex
    assert r"\BedrockTerm{bedrock:elf/terms/" not in main_tex and r"\BedrockTerm{bedrock:isa/terms/" not in main_tex


def test_isa_register_shows_its_name_without_an_anchor(main_tex: str) -> None:
    assert r"\BedrockLink{bedrock:isa/registers/SEGMENT/XS}{\texttt{XS}}" in main_tex
    assert r"\BedrockAnchor{bedrock:isa/registers/SEGMENT/XS}" not in main_tex


def test_preservation_table_shows_xs_as_preserved(c_abi_spec: CAbiSpec, spec_root: Path) -> None:
    table = c_abi_spec.registry.get("c/abi/PRESERVATION")
    assert isinstance(table, Preservation)
    text = tables.preservation(renderer(c_abi_spec, spec_root), table, c_abi_spec.registry)
    segment = next(line for line in text.splitlines() if line.strip().startswith("Segment registers"))
    volatile, preserved = segment.split("&")[1:3]
    assert r"\texttt{XS}" in preserved and r"\texttt{XS}" not in volatile
    assert r"\texttt{GS1}--\texttt{GS4}" in volatile


def test_general_registers_show_as_spans(c_abi_spec: CAbiSpec, spec_root: Path) -> None:
    table = c_abi_spec.registry.get("c/abi/PRESERVATION")
    assert isinstance(table, Preservation)
    text = tables.preservation(renderer(c_abi_spec, spec_root), table, c_abi_spec.registry)
    assert r"General registers & \texttt{R0}--\texttt{R7} & \texttt{R8}--\texttt{R15}\\" in text


def test_128_bit_integer_returns_in_r1_r0(c_abi_spec: CAbiSpec, spec_root: Path) -> None:
    table = c_abi_spec.registry.get("c/abi/RETURN")
    assert isinstance(table, Returns)
    text = tables.returns(renderer(c_abi_spec, spec_root), table)
    assert r"128-bit integer, or \_BitInt(N) with N from 65 through 128 & \texttt{R1}:\texttt{R0}\\" in text


def test_callee_entry_after_call_has_padding(c_abi_spec: CAbiSpec, spec_root: Path) -> None:
    record = c_abi_spec.registry.get("isa/stack_records/NEAR_RETURN")
    assert isinstance(record, StackRecord)
    text = tables.callee_entry(renderer(c_abi_spec, spec_root), record, c_abi_spec.registry.one(Stack))
    assert r"\BedrockStackFrameSPSlot{SP}{\texttt{PC}}" in text
    assert r"\BedrockStackFramePayload{+8}{alignment padding}" in text
    assert r"\BedrockStackFrameSlot{+16}{first stack argument, if present}" in text


def test_callee_entry_after_pcall_has_no_padding(c_abi_spec: CAbiSpec, spec_root: Path) -> None:
    record = c_abi_spec.registry.get("isa/extensions/CFI/stack_records/PROTECTED_NEAR_RETURN")
    assert isinstance(record, StackRecord)
    text = tables.callee_entry(renderer(c_abi_spec, spec_root), record, c_abi_spec.registry.one(Stack))
    assert r"\BedrockStackFrameSlot{+8}{\texttt{PA}}" in text
    assert "alignment padding" not in text
    assert r"\BedrockStackFrameSlot{+16}{first stack argument, if present}" in text


def test_example_listing_comes_from_its_source_file(main_tex: str) -> None:
    assert r"\hspace*{2em}PUSHP PAIR4\par" in main_tex
    assert r"\hspace*{2em}REP R1, (ADD.L [R2++], R0)\par" in main_tex


def test_callee_entry_pads_each_word_up_to_the_declared_first_argument(c_abi_tree: CAbiTree) -> None:
    root = c_abi_tree.root
    replace(root / "c/abi/stack.yaml", "first_argument: 16", "first_argument: 32")
    spec = c_abi_tree.load()
    record = spec.registry.get("isa/stack_records/NEAR_RETURN")
    assert isinstance(record, StackRecord)
    text = tables.callee_entry(renderer(spec, root), record, spec.registry.one(Stack))
    padding = [line.strip() for line in text.splitlines() if "alignment padding" in line]
    assert padding == [
        r"\BedrockStackFramePayload{+8}{alignment padding}",
        r"\BedrockStackFramePayload{+16}{alignment padding}",
        r"\BedrockStackFramePayload{+24}{alignment padding}",
    ]
    assert r"\BedrockStackFrameSlot{+32}{first stack argument, if present}" in text


def test_sret_rule_shows_the_declared_address_register(c_abi_tree: CAbiTree) -> None:
    root = c_abi_tree.root
    replace(
        root / "c/abi/return.yaml", "sret_address: isa/registers/GENERAL/R0", "sret_address: isa/registers/GENERAL/R1"
    )
    spec = c_abi_tree.load()
    table = spec.registry.get("c/abi/RETURN")
    assert isinstance(table, Returns)
    text = tables.returns(renderer(spec, root), table)
    assert r"compound scalable value & sret buffer; its address in \texttt{R1}\\" in text


def test_call_form_shows_its_prose(c_abi_tree: CAbiTree) -> None:
    root = c_abi_tree.root
    (root / "c/abi/plt.tex").write_text("Call through the procedure linkage table\n")
    spec = c_abi_tree.load()
    table = spec.registry.get("c/abi/CALL_RELOCATION")
    assert isinstance(table, CallRelocations)
    text = tables.call_relocations(renderer(spec, root), table)
    plt = next(line for line in text.splitlines() if "R_BEDROCK_PLT32S}" in line)
    assert plt.strip().startswith("Call through the procedure linkage table & ")
