"""The document generator: prose files, fragment calls and the reference it writes (without running LaTeX)."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import pytest
from conftest import Tree

from bedrock.document import reference, renderer
from bedrock.document.layout import callouts, spans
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
    assert document.chapters[:6] == [
        "isa/chapters/terminology/chapter.tex",
        "isa/chapters/registers/chapter.tex",
        "isa/chapters/control_registers/chapter.tex",
        "isa/chapters/encoding/chapter.tex",
        "isa/chapters/cpuid/chapter.tex",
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
    assert "isa/registers/GENERAL}" not in text.replace("bedrock:isa/registers/GENERAL}", "")
    imm16 = text.index(r"\begin{BedrockBitDiagram}{Format: ADD.Q <imm16s>, SP}")
    assert text[imm16 : text.index(r"\end{BedrockBitDiagram}", imm16)].count(r"\BedrockByteRowLabels{0}{3}") == 1
    assert text.count(r"\begin{BedrockListedFormatDiagram}{Segment Register Value Format}") == 2
    assert r"\BedrockAnchor{bedrock:isa/control_registers/UCS}\texttt{UCS}, " in text
    assert text.count(r"\BedrockSelectorRow{}{0x010A}") == 1
    assert text.count(r"\BedrockFieldRow{bedrock:isa/registers/formats/SEGMENT:BASE_PAGE}{BASE\_PAGE}{63..12}") == 1
    assert r"\subsection*{UCS}" not in text


def test_instruction_prose_is_its_detailed_semantics(make_tree: Any, tmp_path: Path) -> None:
    # The register and control-register prose links to these instructions, so the whole document needs them.
    linked = ["eret", "reset", "rdseg", "push", "rdflags", "wrflags", "rdstatus", "wrstatus", "fcall", "clrlink"]
    linked += ["cpuid", "rdpmc", "rdtime", "cfissave", "cfisrestore", "cfiland", "wait", "wake", "illegal"]
    tree: Tree = make_tree(["add", *linked])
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
    pages = text.index(r"\section{FP Instruction Reference}")
    page = text[text.index("{bedrock:isa/extensions/FP/instructions/FADD}", pages) :]
    page = page[: page.index(r"\end{BedrockInstruction}")]
    assert page.count("Required CPUID") == 1
    page = text[text.index("{bedrock:isa/extensions/FP/instructions/FCVTD}", pages) :]
    page = page[: page.index(r"\end{BedrockInstruction}")]
    assert page.count("Required CPUID") == len(spec.registry.get("isa/extensions/FP/instructions/FCVTD").forms)


def test_an_extension_adds_a_section_to_instruction_pages(spec: Any, tmp_path: Path) -> None:
    root = Path(__file__).resolve().parents[2]
    text = write(reference(spec, root), renderer(spec, root), tmp_path).read_text()
    pages = text.index(r"\section{FPTRANSA Instruction Reference}")
    page = text[text.index("{bedrock:isa/extensions/FPTRANSA/instructions/FSINA}", pages) :]
    page = page[: page.index(r"\end{BedrockInstruction}")]
    assert r"\BedrockInstructionField{Contract ID}{1}" in page
    assert r"\item $\sin(+0) = +0$" in page
    assert text.count("{Accuracy Contract}") == sum(
        1 for instruction in spec.extensions.label("FPTRANSA").content(INSTRUCTIONS) if instruction.accuracy_contract
    )


def test_the_register_chapters(spec: Any, tmp_path: Path) -> None:
    root = Path(__file__).resolve().parents[2]
    text = write(reference(spec, root), renderer(spec, root), tmp_path).read_text()
    assert r"\subsection{General-Purpose Registers}\BedrockAnchor{bedrock:isa/registers/GENERAL}" in text
    general = r"{R0--R15}{0--15}{\texttt{0}}{General-purpose register $n$.}"
    assert general in text
    assert r"{PC}{from \BedrockLink{bedrock:isa/control_registers/BOOTPC}{\texttt{BOOTPC}}}" in text
    assert r"\subsubsection*{Segment Register Value}\BedrockAnchor{bedrock:isa/registers/formats/SEGMENT}" in text
    assert r"\BedrockLink{bedrock:isa/registers/formats/SEGMENT}{segment register value}" in text
    assert r"{STATUS}{\texttt{0x10}}" in text
    # FP adds FFLAGS and FSTATUS to the base state registers: they show in the FP chapter, not the base one.
    fp = text.index(r"\section{FP Registers}")
    assert text.index(r"\BedrockAnchor{bedrock:isa/registers/STATE/FFLAGS}") > fp
    assert r"\BedrockValueRow{bedrock:isa/registers/STATE/FSTATUS/RM:NEAREST_EVEN}" in text
    assert r"\BedrockAnchor{bedrock:isa/registers/PERFORMANCE/CYCLE}" in text


def test_the_cpuid_chapters(spec: Any, tmp_path: Path) -> None:
    root = Path(__file__).resolve().parents[2]
    text = write(reference(spec, root), renderer(spec, root), tmp_path).read_text()
    leaf = (
        r"\BedrockLink{bedrock:isa/cpuid/classes/IMPLEMENTATION/PERFORMANCE_COUNTERS}{\texttt{PERFORMANCE\_COUNTERS}}"
    )
    assert r"\BedrockLeafRow{0x00000002}{0x0002}{" + leaf + "}{0x0000--0x0003}" in text
    assert r"\texttt{0x0000000200020000~\textbar{}~index}" in text
    descriptors = "bedrock:isa/cpuid/classes/IMPLEMENTATION/CACHE_TOPOLOGY/DESCRIPTORS"
    assert r"\BedrockIndexRow{" + descriptors + r"}{0x0002--0xFFFF}" in text
    # An extension's discovery leaf comes from its availability bit: FP is bit 0 of directory index 1, leaf 1.
    fp = text.index(r"\section{FP CPUID Discovery}")
    assert text.index(r"\texttt{0x0000000100010000~\textbar{}~index}") > fp
    assert (
        r"\BedrockIndexRow{}{0x0001}{\BedrockLink{bedrock:isa/extensions/FPTRANSA/instructions/FSINA}{FSINA}}" in text
    )


def test_a_name_too_wide_for_its_field_hangs_from_a_leader_line(spec: Any) -> None:
    status = spec.registry.get("isa/registers/STATE/STATUS")
    placed = callouts(spans(status.layout, dict(status.fields.labelled())), status.layout.width)
    assert {callout.span.field.name for callout in placed} == {"UO", "EDEPTH", "IE", "PM", "RF", "TF", "NI", "EA"}
    # No two names at one depth overlap: each depth holds names in distinct columns.
    depths = [(callout.depth, callout.span.msb) for callout in placed]
    assert len(depths) == len(set(depths))


def test_cpuid_fields_say_what_each_value_means(spec: Any, tmp_path: Path) -> None:
    root = Path(__file__).resolve().parents[2]
    text = write(reference(spec, root), renderer(spec, root), tmp_path).read_text()
    assert "abbreviates" not in text
    assert r"\BedrockFormatCallout{SPECFENCE}{1}" in text
    bf = r"{Bit-field extract and insert instructions.\newline 1: \BedrockLink{bedrock:isa/instructions/BFEXTS}"
    assert bf in text
    fptransa = r"1: the \BedrockLink{bedrock:isa/extensions/FPTRANSA}{\texttt{FPTRANSA}} extension is available."
    assert fptransa + r" It also needs \BedrockLink{bedrock:isa/extensions/FP}{\texttt{FP}}." in text
    assert r"\BedrockAnchor{bedrock:isa/extensions/FPTRANSA}" in text
    assert r"{UNIFIED}{Unified cache.}" in text


def test_the_encoding_chapter(spec: Any, tmp_path: Path) -> None:
    root = Path(__file__).resolve().parents[2]
    text = write(reference(spec, root), renderer(spec, root), tmp_path).read_text()
    # Decode results in the order of U-201: the first condition that holds gives the event.
    results = text[text.index("Decode checks the conditions below in order") :]
    results = results[: results.index("\\end{enumerate}")]
    order = [
        "INVALID_OPCODE",
        "TRUNCATED_INSTRUCTION",
        "INVALID_OPCODE",
        "UNAVAILABLE_INSTRUCTION_EXTENSION",
    ]
    order += [
        "RESERVED_INSTRUCTION_ENCODING",
        "INVALID_ADDRESSING_FORM",
        "TRUNCATED_INSTRUCTION",
        "INVALID_ADDRESSING_FORM",
    ]
    order += ["RESERVED_INSTRUCTION_ENCODING", "INVALID_OPERAND_RELATION"]
    found = re.findall(r"EXCEPTION/([A-Z_]+)\}", results)
    assert found == order
    # Bits 7..2 of byte 0: 0 and 10 are fixed lengths, 11LLLL is 3 + L bytes up to 17; L = 15 is invalid.
    assert r"\texttt{0xxxxx} & 1\\" in text and r"\texttt{10xxxx} & 2\\" in text
    assert r"\texttt{110000} & 3\\" in text and r"\texttt{111110} & 17\\" in text
    assert r"\texttt{111111} & invalid\\" in text
    assert r"\textbf{Class value (byte 0 bits 1..0, byte 1 bits 7..2)}" in text
    assert r"\texttt{MEDIUM} & \texttt{11} & 0--239 & 3 & 3 through 17\\" in text
    assert r"\texttt{CUSTOM} & \texttt{11} & 255 (custom extensions) & 5 & 5 through 17\\" in text
    assert r"\begin{BedrockBitDiagram}{Format: MOV.\{L|Q\} Rn, Rn}" in text
    # The header figure: each framing up to the end of the byte that holds its last framing or class bit.
    assert r"\BedrockBitFixed{10}{2}\BedrockBitVariable{E}{6}}" in text
    assert r"\BedrockBitFixed{11}{2}\BedrockBitVariable{L}{4}\BedrockBitVariable{C}{2}\BedrockBitGap{1}" in text
    assert r"\BedrockBitVariable{C}{6}\BedrockBitVariable{E}{2}}" in text
    assert r"Opcode space & 1 through 6\\" in text and r"Padding & 0 through 14\\" in text
    # The opcode map: ILLEGAL is byte 0x00, and MEDIUM has no unassigned row in another space's class values.
    assert r"\texttt{0000000} &  & \BedrockLink{bedrock:isa/instructions/ILLEGAL}{\texttt{ILLEGAL}} & --\\" in text
    medium = text[text.index("{MEDIUM Opcode Space Map}") : text.index("{LONG Opcode Space Map}")]
    assert r"\texttt{1111" not in medium
    assert "{CUSTOM Opcode Space Map}" not in text


def test_the_opcode_map_tells_forms_apart_by_field_values(spec: Any, tmp_path: Path) -> None:
    root = Path(__file__).resolve().parents[2]
    text = write(reference(spec, root), renderer(spec, root), tmp_path).read_text()
    link = r"\\BedrockLink\{[^}]*\}\{\\texttt\{([^}]*)\}\}"
    rows = re.findall(r"^  \\texttt\{([^}]*)\} & (.*?) & (?:" + link + r"|unassigned) &", text, re.M)
    shown: dict[tuple[str, str], str] = {}
    for bits, values, name in rows:
        if name:
            assert (bits, values) not in shown, f"{name} and {shown[bits, values]} show the same row {bits} {values}"
            shown[bits, values] = name
    # VADD takes the integer sizes B through Q, VFADD the floating-point sizes H, S and D, in the same bits.
    add, fadd = "1111110111100000xxx0..............", r"\texttt{x}: "
    assert shown[add, fadd + "0--3"] == "VADD" and shown[add, fadd + "5--7"] == "VFADD"
    # SET is condition 0 in the bits where SETcc takes the conditions 2 through 15.
    assert shown["1000000000....", ""] == "SET" and shown["100000cccc....", r"\texttt{c}: 2--15"] == "SETcc"
