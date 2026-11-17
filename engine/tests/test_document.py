"""The document generator: prose files, fragment calls and the reference it writes (without running LaTeX)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
from conftest import Tree

from bedrock.document import reference, renderer
from bedrock.errors import LoadError
from bedrock.generator.document import write
from bedrock.generator.latex import escape, label
from bedrock.instruction.kind import INSTRUCTIONS

ADD = "isa/instructions/add/instruction.yaml"


def test_escape_and_label() -> None:
    assert escape("EVENT_CODE & 50%") == r"EVENT\_CODE \& 50\%"
    assert escape(r"finite $x$ with $|x| \le \pi/4$ & 5$") == r"finite $x$ with $|x| \le \pi/4$ \& 5\$"
    assert label("isa/terms/effective address (EA)") == "bedrock:isa/terms/effective-address--EA-"
    assert label("isa/control_registers/UINFO#EVENT_CODE") == "bedrock:isa/control_registers/UINFO:EVENT_CODE"


def test_the_reference_has_the_base_chapters(spec: Any, tmp_path: Path) -> None:
    root = Path(__file__).resolve().parents[2]
    document = reference(spec, root)
    assert document.chapters[:3] == [
        "isa/chapters/terminology/chapter.tex",
        "isa/chapters/control_registers/chapter.tex",
        "isa/chapters/instruction_reference/chapter.tex",
    ]
    assert "isa/extensions/fp/chapters/instruction_reference/chapter.tex" in document.chapters
    text = write(document, renderer(spec, root), tmp_path).read_text()
    assert r"\BedrockTerm{bedrock:isa/terms/LOGICAL_PROCESSOR}{logical processor}" in text
    assert r"\BedrockSelectorRow{}{0x0400}{\hyperref[bedrock:isa/control_registers/DTRSEL]{DTRSEL}}" in text
    assert r"\BedrockFieldRow{bedrock:isa/control_registers/DTRSEL:BANK}{BANK}{17..16}" in text
    assert r"\BedrockCodeLine{ADD.Q 8, SP}" in text
    assert r"\BedrockCodeLine{ADC.\{B|W|L|Q\} <ea>, Rn}" in text
    assert r"\BedrockCodeLine{LDP <ea>, PAIRn}" in text
    assert r"\BedrockCodeLine{RDCR <imm16>, Rn}" in text and r"\BedrockCodeLine{ADD.Q imm8, SP}" in text
    assert r"\BedrockCodeLine{CALL <imm16s>}" in text and r"\BedrockCodeLine{CALL <imm32s>}" in text
    assert r"\BedrockCodeLine{FETCHADD.\{B|W|L|Q\}/order Rn, <ea>}" in text
    assert r"\BedrockCodeLine{PTQUERY pt\_level, Rn, Rn}" in text
    assert r"\BedrockCodeLine{SETF flags\_bitmap}" in text
    assert r"\BedrockCodeLine{EXTRACT.\{B|W|L|Q\} imm7, Rn, Rn}" in text
    assert r"\BedrockFragment" not in text
    units = [spec.base, *spec.extensions]
    forms = sum(len(instruction.forms) for unit in units for instruction in unit.content(INSTRUCTIONS))
    assert text.count(r"\begin{BedrockInstructionForm}") == forms
    assert r"\texttt{z} & \texttt{size} & Operation size: B, W, L or Q\\" in text
    assert r"\texttt{e} & \texttt{dst} & <ea> (EA), read and written\\" in text
    assert r"\texttt{i} & \texttt{pt\_level} & Enumerated value\\" in text
    assert "isa/registers/GENERAL}" not in text
    imm16 = text.index(r"\begin{BedrockBitDiagram}{Format: ADD.Q <imm16s>, SP}")
    assert text[imm16 : text.index(r"\end{BedrockBitDiagram}", imm16)].count(r"\BedrockByteRowLabels{0}{3}") == 1
    assert text.count(r"\begin{BedrockListedFormatDiagram}{Segment Register Value Format}") == 1
    assert r"\BedrockAnchor{bedrock:isa/control_registers/UCS}\texttt{UCS}, " in text
    assert text.count(r"\BedrockSelectorRow{}{0x010A}") == 1
    assert r"\BedrockFieldRow{bedrock:isa/registers/formats/SEGMENT:BASE_PAGE}{BASE\_PAGE}{63..12}" in text
    assert r"\subsection*{UCS}" not in text


def test_instruction_prose_is_its_detailed_semantics(make_tree: Any, tmp_path: Path) -> None:
    # The control-register prose links to ERET and RESET, so the whole document needs them.
    tree: Tree = make_tree(["add", "eret", "reset"])
    tree.write("isa/instructions/add/semantics.tex", "ADD adds its operands.\n")
    spec = tree.load()
    text = write(reference(spec, tree.root), renderer(spec, tree.root), tmp_path / "out").read_text()
    assert "Detailed Semantics}\nADD adds its operands." in text


def test_listed_prose_exists(make_tree: Any) -> None:
    tree: Tree = make_tree(["add"])
    (tree.root / "isa/instructions/add/semantics.tex").unlink()
    with pytest.raises(LoadError, match="prose names semantics, but .* does not exist"):
        tree.load()


def test_an_element_inside_a_file_has_no_prose(make_tree: Any) -> None:
    tree: Tree = make_tree()
    tree.replace("isa/opcode_space.yaml", '    framing: "0"\n', '    framing: "0"\n    prose: [extrashort]\n')
    with pytest.raises(LoadError, match="only a declaration with a file of its own has prose"):
        tree.load()


def test_a_fragment_call_names_a_known_fragment(make_tree: Any, tmp_path: Path) -> None:
    tree: Tree = make_tree()
    tree.write("isa/chapters/terminology/chapter.tex", "\\BedrockFragment{isa}{nothing}\n")
    spec = tree.load()
    with pytest.raises(LoadError, match="isa has no fragment 'nothing'"):
        write(reference(spec, tree.root), renderer(spec, tree.root), tmp_path / "out")
    tree.write("isa/chapters/terminology/chapter.tex", "\\BedrockFragment{isa/nowhere}{terms}\n")
    with pytest.raises(LoadError, match="names isa/nowhere, which no declaration or collection has"):
        write(reference(spec, tree.root), renderer(spec, tree.root), tmp_path / "out")


def test_a_selected_group_writes_its_notation(make_tree: Any) -> None:
    tree: Tree = make_tree(["add"])
    tree.replace("isa/registers/general/group.yaml", "notation: Rn\n", "")
    with pytest.raises(LoadError, match="isa/registers/GENERAL has no notation, so .* has no assembler syntax"):
        tree.load()


def test_a_shared_cpuid_requirement_shows_once(spec: Any, tmp_path: Path) -> None:
    root = Path(__file__).resolve().parents[2]
    text = write(reference(spec, root), renderer(spec, root), tmp_path).read_text()
    page = text[text.index("{bedrock:isa/extensions/FP/instructions/FADD}") :]
    page = page[: page.index(r"\end{BedrockInstruction}")]
    assert page.count("Required CPUID") == 1
    page = text[text.index("{bedrock:isa/extensions/FP/instructions/FCVTD}") :]
    page = page[: page.index(r"\end{BedrockInstruction}")]
    assert page.count("Required CPUID") == len(spec.registry.get("isa/extensions/FP/instructions/FCVTD").forms)


def test_an_extension_adds_a_section_to_instruction_pages(spec: Any, tmp_path: Path) -> None:
    root = Path(__file__).resolve().parents[2]
    text = write(reference(spec, root), renderer(spec, root), tmp_path).read_text()
    page = text[text.index("{bedrock:isa/extensions/FPTRANSA/instructions/FSINA}") :]
    page = page[: page.index(r"\end{BedrockInstruction}")]
    assert r"\BedrockInstructionField{Contract ID}{1 (revision 1)}" in page
    assert r"\item $\sin(+0) = +0$" in page
    assert text.count("{Accuracy Contract}") == sum(
        1 for instruction in spec.extensions.label("FPTRANSA").content(INSTRUCTIONS) if instruction.accuracy_contract
    )
