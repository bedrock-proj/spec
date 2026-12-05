"""Tests for ISA Reference Manual rendering, fragments, extension hooks, Contract 2 compliance, and preview build."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path as FsPath
from typing import Protocol

import pytest

from bedrock.declaration.error import LoadError
from bedrock.document import assemble_chapters, chosen_instructions, render_document, write_document
from bedrock.latex.build import preview
from bedrock.specification import Isa

SPEC_ROOT = FsPath(__file__).resolve().parents[4]


class _Tree(Protocol):
    def write(self, relative: str, body: str) -> None: ...
    def append(self, listing: str, member: str) -> None: ...
    def load(self) -> Isa: ...


type _MakeTree = Callable[..., _Tree]


@pytest.fixture(scope="session")
def full_reference_tex(isa_spec: Isa) -> str:
    """Rendered LaTeX source for the complete ISA + extensions + unlisted instructions."""
    return render_document(isa_spec)


def test_assemble_chapters_and_full_render_contents(isa_spec: Isa, full_reference_tex: str) -> None:
    assembled = assemble_chapters(isa_spec)
    slugs = [ch.slug for ch in assembled]
    assert slugs[:5] == ["overview", "terminology", "registers", "data_formats", "control_registers"]
    assert "instruction_reference" in slugs
    assert "common_model" in slugs

    # Base sizes, integer ranges, FP sizes, and special values render cleanly without escaping regressions.
    assert r"\texttt{B} & Byte & 1 & None\\" in full_reference_tex
    assert r"\texttt{B} & $0$ through $255$ & $-128$ through $127$\\" in full_reference_tex
    assert r"\BedrockFormatRow{Q signed}{%" in full_reference_tex
    assert r"\texttt{H} & binary16 & 5 & 10\\" in full_reference_tex
    assert r"Default NaN & \texttt{0x7E00} & \texttt{0x7FC00000} & \texttt{0x7FF8000000000000}\\" in full_reference_tex
    assert (
        r"Largest positive finite & \texttt{0x7BFF} & \texttt{0x7F7FFFFF} & \texttt{0x7FEFFFFFFFFFFFFF}\\"
        in full_reference_tex
    )
    assert r"\textbackslash{}" not in full_reference_tex

    # FMOVCR constants, FP FFLAGS hook, FPTRANSA Accuracy Contract & Contract Result, Vector EA/operand hooks.
    assert (
        r"\texttt{0x10} & \texttt{PI} & $\pi$ & \texttt{0x40490FDB} & \texttt{0x400921FB54442D18}\\"
        in full_reference_tex
    )
    assert r"$\arcsin(+0) = +0$" in full_reference_tex
    assert "Contract Result Format" in full_reference_tex
    assert "VLEN / 8" in full_reference_tex
    assert "Gather or scatter element address." in full_reference_tex

    # Unlisted instruction rendered and added-field extension attribution kept.
    assert "Vector Add" in full_reference_tex
    assert "LANDING\\_PENDING state of the outer user-origin context. (CFI)" in full_reference_tex

    # Contract 2 macros kept cleanly with zero legacy TikZ/callout/texttt-ref regressions.
    assert r"\BedrockAbiLayersDiagram[Architecture and ABI Layers]{0}" in full_reference_tex
    assert r"\BedrockAddressTranslationDiagram" in full_reference_tex
    assert r"\BedrockRepeatStepsDiagram" in full_reference_tex
    assert (
        r"\BedrockInstructionGroupSection{Base Instructions}{bedrock-section:instruction_reference:base-instructions}"
        in full_reference_tex
    )
    assert r"\BedrockRef[\texttt" not in full_reference_tex
    assert "BedrockListedTikzDiagram" not in full_reference_tex
    assert "BedrockFormatRowLabelDrop" not in full_reference_tex
    assert "BedrockFormatCallout" not in full_reference_tex


def test_select_chapter_and_instruction_filtering(isa_spec: Isa) -> None:
    text = render_document(isa_spec, chapters=["registers"], instructions=["CMP"])
    assert r"\section{Registers}" in text
    assert r"\section{Instruction Reference}" in text
    assert r"\begin{BedrockInstruction}{CMP}{Compare}" in text
    assert r"\begin{BedrockInstruction}{ADD}{Add}" not in text

    with pytest.raises(LoadError, match="no instruction NO_SUCH_INST"):
        chosen_instructions(isa_spec, ["NO_SUCH_INST"])


def test_operand_role_and_standalone_format_fragment(make_tree: _MakeTree) -> None:
    tree = make_tree(["cmp"])
    tree.append("isa/registers/formats/format.yaml", "probe")
    tree.write(
        "isa/registers/formats/probe/format.yaml",
        """\
        identifier: PROBE
        name: "probe value"
        description: "Two flags."
        layout: "AB"
        fields:
          A: {name: HIGH, description: "The high flag."}
          B: {name: LOW, description: "The low flag."}
        """,
    )
    tree.write(
        "isa/instructions/cmp/semantics.tex",
        "CMP writes no value.\n\\BedrockFragment{isa/registers/formats/PROBE}{layout}\n",
    )
    loaded = tree.load()
    rendered = render_document(loaded, instructions=["CMP"])
    assert r"\begin{BedrockListedFormatDiagram}{Probe Value Format}" in rendered
    assert r"{HIGH}{1}{The high flag.}" in rendered
    assert r"\texttt{rhs} & Register. The value that CMP subtracts from $\mathtt{lhs}$.\\" in rendered
    assert r"\texttt{size} & Operation size: L or Q\\" in rendered


def test_write_and_preview_instruction_pdf(isa_spec: Isa, tmp_path: FsPath) -> None:
    main_tex = write_document(isa_spec, tmp_path / "preview", instructions=["ADD"])
    pdf = preview(main_tex, SPEC_ROOT / "style")
    assert pdf.is_file()
