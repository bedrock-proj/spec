"""The document generator: prose files, fragment calls and the reference it writes (without running LaTeX)."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import pytest
from conftest import Tree, once

from bedrock.document import INSTRUCTION_REFERENCE, ea, reference, renderer, select
from bedrock.document.instruction import chosen_instructions
from bedrock.document.layout import callouts, spans
from bedrock.errors import LoadError
from bedrock.generator.document import write
from bedrock.generator.latex import escape, label
from bedrock.instruction.kind import INSTRUCTIONS
from bedrock.stack_record.kind import STACK_RECORDS

ADD = "isa/instructions/add/instruction.yaml"
# The instructions that the prose of the Instruction Reference chapter links to, for a tree that builds the chapter.
REFERENCE_LINKS = ("repcc",)


@pytest.fixture(scope="session")
def reference_text(spec: Any, spec_root: Path, tmp_path_factory: pytest.TempPathFactory) -> str:
    """The reference that the spec of spec_root writes, written once per test run."""

    def build(output: Path) -> None:
        write(reference(spec, spec_root), renderer(spec, spec_root), output)

    return (once(tmp_path_factory, "reference", build) / "main.tex").read_text()


def test_escape_and_label() -> None:
    assert escape("EVENT_CODE & 50%") == r"EVENT\_CODE \& 50\%"
    assert escape(r"finite $x$ with $|x| \le \pi/4$ & 5$") == r"finite $x$ with $|x| \le \pi/4$ \& 5\$"
    assert label("isa/terms/effective address (EA)") == "bedrock:isa/terms/effective-address--EA-"
    assert label("isa/control_registers/UINFO#EVENT_CODE") == "bedrock:isa/control_registers/UINFO:EVENT_CODE"


def test_the_reference_has_the_base_chapters(spec: Any, reference_text: str) -> None:
    root = Path(__file__).resolve().parents[2]
    document = reference(spec, root)
    assert [files[0] for files in document.chapters[:19]] == [
        "isa/chapters/overview/chapter.tex",
        "isa/chapters/terminology/chapter.tex",
        "isa/chapters/registers/chapter.tex",
        "isa/chapters/data_formats/chapter.tex",
        "isa/chapters/control_registers/chapter.tex",
        "isa/chapters/encoding/chapter.tex",
        "isa/chapters/effective_address/chapter.tex",
        "isa/chapters/address_translation/chapter.tex",
        "isa/chapters/memory_model/chapter.tex",
        "isa/chapters/instruction_execution/chapter.tex",
        "isa/chapters/flags/chapter.tex",
        "isa/chapters/repeated_scalar_execution/chapter.tex",
        "isa/chapters/privileged_execution/chapter.tex",
        "isa/chapters/time/chapter.tex",
        "isa/chapters/events/chapter.tex",
        "isa/chapters/debug/chapter.tex",
        "isa/chapters/cpuid/chapter.tex",
        "isa/chapters/state_records/chapter.tex",
        "isa/chapters/instruction_reference/chapter.tex",
    ]
    assert document.chapters[3] == [
        "isa/chapters/data_formats/chapter.tex",
        "isa/extensions/fp/chapters/data_formats/chapter.tex",
        "isa/extensions/vector/chapters/data_formats/chapter.tex",
        "isa/extensions/vectorfp/chapters/data_formats/chapter.tex",
    ]
    assert "isa/extensions/fp/chapters/instruction_reference/chapter.tex" in document.chapters[18]
    assert ["isa/extensions/fptransa/chapters/common_model/chapter.tex"] in document.chapters
    text = reference_text
    assert r"\BedrockTerm{bedrock:isa/terms/LOGICAL_PROCESSOR}{logical processor}" in text
    assert r"\BedrockAnchor{bedrock:isa/SIZE:B}\texttt{B} & Byte & 1 & None\\" in text
    assert r"\BedrockFormatField{extension}{56}" in text
    assert r"\BedrockAnchor{bedrock:isa/extensions/FP/SIZE:H}\texttt{H} & Half & 2 & FP\\" in text
    # IEEE 754-2019 Table 3.5: binary16 has w = 5 and t = 10.
    assert r"\texttt{H} & binary16 & 5 & 10\\" in text
    assert r"Default NaN & \texttt{0x7E00} & \texttt{0x7FC00000} & \texttt{0x7FF8000000000000}\\" in text
    assert r"Largest positive finite & \texttt{0x7BFF} & \texttt{0x7F7FFFFF} & \texttt{0x7FEFFFFFFFFFFFFF}\\" in text
    assert r"\texttt{B} & $0$ through $255$ & $-128$ through $127$\\" in text
    assert r"\BedrockFormatRow{Q signed}{%" in text
    assert r"\BedrockFormatField{$S$}{1}" in text and r"\BedrockFormatField{$T$}{10}" in text
    assert text.count(r"\subsection{Floating-Point Registers}") == 1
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
    assert r"\texttt{e} & \texttt{dst} & <ea> (EA), its value. " in text
    assert r"\texttt{i} & \texttt{pt\_level} & Enumerated value. " in text
    assert "isa/registers/GENERAL}" not in text.replace("bedrock:isa/registers/GENERAL}", "")
    imm16 = text.index(r"\begin{BedrockBitDiagram}{Format: ADD.Q <imm16s>, SP}")
    assert text[imm16 : text.index(r"\end{BedrockBitDiagram}", imm16)].count(r"\BedrockByteRowLabels{0}{3}") == 1
    assert text.count(r"\begin{BedrockListedFormatDiagram}{Segment Register Value Format}") == 2
    assert r"\BedrockAnchor{bedrock:isa/control_registers/UCS}\texttt{UCS}, " in text
    assert text.count(r"\BedrockSelectorRow{}{0x010A}") == 1
    assert text.count(r"\BedrockFieldRow{bedrock:isa/registers/formats/SEGMENT:BASE_PAGE}{BASE\_PAGE}{63..14}") == 1
    assert r"\subsection*{UCS}" not in text


def test_the_extension_table_gives_each_unit_with_its_dependencies_and_availability(reference_text: str) -> None:
    rows = [line.strip() for line in reference_text.splitlines() if line.strip().startswith(r"\BedrockExtensionRow{")]
    assert [re.match(r"\\BedrockExtensionRow\{([^}]*)\}", row).group(1) for row in rows] == [  # type: ignore[union-attr]
        "BASE",
        "FP",
        "FPTRANSA",
        "VECTOR",
        "VECTORFP",
        "WAIT",
        "CFI",
    ]
    assert rows[0].startswith(r"\BedrockExtensionRow{BASE}{none}{always present}")
    vectorfp = rows[4]
    assert label("isa/extensions/VECTOR") in vectorfp and label("isa/extensions/FP") in vectorfp
    assert label("isa/cpuid/classes/EXTENSION/EXTENSION_DIRECTORY/FEATURES#VECTORFP") in vectorfp


def test_the_field_index_links_every_field_of_a_declaration(spec: Any, reference_text: str) -> None:
    # The canonical field name table of the old manual missed STATUS.UO and STATUS.EDEPTH (goal.md 3절).
    rows = [line.strip() for line in reference_text.splitlines() if line.strip().startswith(r"\BedrockFieldIndexRow{")]
    status = next(
        row for row in rows if row.startswith(r"\BedrockFieldIndexRow{\BedrockLink{bedrock:isa/registers/STATE/STATUS}")
    )
    fields = list(spec.registry.get("isa/registers/STATE/STATUS").fields.labelled())
    for _, field in fields:
        assert label(field.path) in status, field.name
    assert {"UO", "EDEPTH"} <= {field.name for _, field in fields}
    parameters = [row for row in rows if "{PARAMETERS}" in row]
    assert len(parameters) == 5 and len(set(parameters)) == 5


def test_the_selector_table_gives_access_and_reset(reference_text: str) -> None:
    # U-264, U-265: ICAP is read-only and holds an implementation value; PTCR is read/write and resets to 0.
    def row(name: str) -> str:
        found = re.search(
            r"\\BedrockSelectorRow\{\}\{0x[0-9A-F]{4}\}\{\\hyperref\[[^]]*\]\{" + name + r"\}\}(.*)", reference_text
        )
        assert found is not None, name
        return found.group(1)

    assert row("ICAP").startswith("{read-only}{implementation value}")
    assert row("ITOP").startswith("{read-only}{")
    assert row("PTCR").startswith(r"{read/write}{\texttt{0}}")


def test_a_preview_holds_only_the_named_chapters(spec: Any) -> None:
    document = reference(spec, Path(__file__).resolve().parents[2])
    assert document.only(["encoding", "isa/extensions/fp/chapters/effective_address"]).chapters == [
        ["isa/chapters/encoding/chapter.tex"],
        [
            "isa/chapters/effective_address/chapter.tex",
            "isa/extensions/fp/chapters/effective_address/chapter.tex",
            "isa/extensions/vector/chapters/effective_address/chapter.tex",
        ],
    ]
    assert len(document.only(["cpuid"]).chapters) == 1
    with pytest.raises(LoadError, match="no chapter 'nowhere'"):
        document.only(["nowhere"])


def test_instruction_prose_is_its_detailed_semantics(make_tree: Any, tmp_path: Path) -> None:
    # The chapter prose links to these instructions, so the whole document needs them.
    linked = ["eret", "reset", "rdseg", "push", "rdflags", "wrflags", "rdstatus", "wrstatus", "fcall", "clrlink"]
    linked += ["cpuid", "rdpmc", "rdtime", "cfissave", "cfisrestore", "cfiland", "wait", "wake", "illegal"]
    linked += ["lea", "seglea", "repcc", "ldp", "vgather", "vscatter", "vmov", "fneg", "fmadd", "vextzq"]
    linked += [
        "cmp",
        "test",
        "setcc",
        "cmpjcc",
        "testjcc",
        "fcmp",
        "ftest",
        "movuc",
        "crc32",
        "bic",
        "flshdcache",
        "fcvts",
        "invpage",
        "invasid",
        "invtlb",
        "vtop",
        "ptquery",
        "swpt",
        "swpta",
        "afence",
        "rfence",
        "wfence",
        "wrbkdcache",
        "invdcache",
        "invicache",
        "synccache",
        "cmpxchg",
        "cmpxchgp",
        "fetchadd",
        "jcc",
        "xor",
        "syscall",
        "halt",
        "tarm",
        "tcancel",
        "rdcr",
        "wrcr",
        "bkpt",
        "call",
        "callcc",
        "ret",
        "pushp",
        "fpcall",
        "pcall",
        "pret",
        "save",
        "restore",
        "ssave",
        "srestore",
        "fsave",
        "frestore",
        "fatana",
        "vsave",
        "vrestore",
        "fround",
        "ftrunc",
        "ffloor",
        "fceil",
        "fint",
        "fmin",
        "lcall",
        "lret",
        "plcall",
        "plret",
    ]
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


def test_listed_control_register_prose_exists(make_tree: Any) -> None:
    tree: Tree = make_tree()
    (tree.root / "isa/registers/formats/segment/control_registers.tex").unlink()
    with pytest.raises(LoadError, match="control_register_prose names control_registers, but .* does not exist"):
        tree.load()


def test_a_shared_format_section_gives_the_rule_of_its_control_registers_once(reference_text: str) -> None:
    # The WRCR rule of the segment value control registers is in the shared section, not in each description.
    assert reference_text.count("accepts a complete valid segment value") == 1
    section = reference_text.split("Segment Register Value Control Registers", 1)[1].split("subsection", 1)[0]
    assert "accepts a complete valid segment value" in section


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


def test_a_shared_cpuid_requirement_shows_once(spec: Any, reference_text: str) -> None:
    text = reference_text
    pages = text.index(r"\subsection{FP Instructions}")
    page = text[text.index(r"\begin{BedrockInstruction}{FADD}", pages) :]
    page = page[: page.index(r"\end{BedrockInstruction}")]
    assert page.count("Required CPUID") == 1
    page = text[text.index(r"\begin{BedrockInstruction}{FCVTD}", pages) :]
    page = page[: page.index(r"\end{BedrockInstruction}")]
    assert page.count("Required CPUID") == len(spec.registry.get("isa/extensions/FP/instructions/FCVTD").forms)


def test_the_repeat_field_names_what_repcc_observes(reference_text: str) -> None:
    text = reference_text

    def field(name: str) -> str:
        page = text[text.index(r"\begin{BedrockInstruction}{" + name + "}") :]
        page = page[: page.index(r"\end{BedrockInstruction}")]
        return page[page.index(r"\BedrockInstructionField{Repeat}") :].split("\n", 1)[0]

    assert r"\texttt{REP} and \BedrockLink{bedrock:isa/instructions/REPcc}{\texttt{REPcc}} eligible" in field("INCF")
    assert r"{\texttt{REPcc}} observes \texttt{dst}" in field("INCF")
    assert r"{\texttt{REPcc}} observes a computed value" in field("CMP")
    assert field("FADD") == r"\BedrockInstructionField{Repeat}{\texttt{REP} eligible}"


def test_an_alias_has_its_own_syntax_line(reference_text: str) -> None:
    text = reference_text
    page = text[text.index(r"\begin{BedrockInstruction}{REPcc}") :]
    syntax = page[: page.index(r"\end{BedrockSyntax}")]
    assert r"\BedrockCodeLine{REPcc Rn, <instruction>}" in syntax
    assert r"\BedrockCodeLine{REP Rn, <instruction>}" in syntax


def test_an_extension_adds_a_section_to_instruction_pages(spec: Any, reference_text: str) -> None:
    text = reference_text
    pages = text.index(r"\subsection{FPTRANSA Instructions}")
    page = text[text.index(r"\begin{BedrockInstruction}{FSINA}", pages) :]
    page = page[: page.index(r"\end{BedrockInstruction}")]
    assert r"\BedrockInstructionField{Contract ID}{1}" in page
    assert r"\item $\sin(+0) = +0$" in page
    assert text.count("{Accuracy Contract}") == sum(
        1 for instruction in spec.extensions.label("FPTRANSA").content(INSTRUCTIONS) if instruction.accuracy_contract
    )


def test_the_register_chapters(reference_text: str) -> None:
    text = reference_text
    assert r"\subsection{General-Purpose Registers}\BedrockAnchor{bedrock:isa/registers/GENERAL}" in text
    general = r"{\texttt{R0}--\texttt{R15}}{\texttt{0}--\texttt{15}}{\texttt{0}}{General-purpose register $n$.}"
    assert general in text
    assert r"{\texttt{PC}}{from \BedrockLink{bedrock:isa/control_registers/BOOTPC}{\texttt{BOOTPC}}}" in text
    assert r"\subsubsection*{Segment Register Value}\BedrockAnchor{bedrock:isa/registers/formats/SEGMENT}" in text
    assert r"\BedrockLink{bedrock:isa/registers/formats/SEGMENT}{segment register value}" in text
    assert r"{\texttt{STATUS}}{\texttt{0x10}}" in text
    # FP adds FFLAGS and FSTATUS to the base state registers: they show in the state table, the description ending
    # with their extension in parentheses.
    state = text.index(r"\begin{BedrockRegisterTable}{State Registers}")
    fflags = text.index(r"\BedrockAnchor{bedrock:isa/registers/STATE/FFLAGS}")
    assert state < fflags < text.index(r"\end{BedrockRegisterTable}", state)
    assert r"{\texttt{FFLAGS}}{\texttt{0}}{Accrued IEEE 754 floating-point exception flags. (FP)}" in text
    assert r"These registers are part of the FP extension." in text
    assert r"\section{FP Registers}" not in text
    assert r"\BedrockValueRow{bedrock:isa/registers/STATE/FSTATUS/RM:NEAREST_EVEN}" in text
    assert r"\BedrockAnchor{bedrock:isa/registers/PERFORMANCE/CYCLE}" in text
    # A group with a pair notation gives it with the notation of one register.
    assert (
        "an operand that selects one is written Fn, and an operand that selects a register pair is written FPAIRn."
        in text
    )


def test_the_cpuid_chapters(reference_text: str) -> None:
    text = reference_text
    leaf = (
        r"\BedrockLink{bedrock:isa/cpuid/classes/IMPLEMENTATION/PERFORMANCE_COUNTERS}{\texttt{PERFORMANCE\_COUNTERS}}"
    )
    assert r"\BedrockLeafRow{0x00000002}{0x0002}{" + leaf + "}{0x0000--0x0003}" in text
    # A TBD field keeps its row and shows the mark after its name; the fields beside it do not.
    assert r"{SHARING\_ID\BedrockTBD{}}{63..32}" in text and r"{LINE\_LOG2}{11..6}" in text
    assert r"\texttt{0x0000000200020000~\textbar{}~index}" in text
    descriptors = "bedrock:isa/cpuid/classes/IMPLEMENTATION/CACHE_TOPOLOGY/DESCRIPTORS"
    assert r"\BedrockIndexRow{" + descriptors + r"}{0x0002--0xFFFF}" in text
    # An extension's discovery leaf comes from its availability bit: FP is bit 0 of directory index 1, leaf 1.
    fp = text.index(r"\subsection{FP Discovery}")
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


def test_cpuid_fields_say_what_each_value_means(reference_text: str) -> None:
    text = reference_text
    assert "abbreviates" not in text
    assert r"\BedrockFormatCallout{SPECFENCE}{1}" in text
    bf = r"{Bit-field extract and insert instructions.\newline 1: \BedrockLink{bedrock:isa/instructions/BFEXTS}"
    assert bf in text
    fptransa = r"1: the \BedrockLink{bedrock:isa/extensions/FPTRANSA}{\texttt{FPTRANSA}} extension is available."
    assert fptransa + r" It also needs \BedrockLink{bedrock:isa/extensions/FP}{\texttt{FP}}." in text
    assert r"\BedrockAnchor{bedrock:isa/extensions/FPTRANSA}" in text
    assert r"{UNIFIED}{Unified cache.}" in text


def test_the_encoding_chapter(reference_text: str) -> None:
    text = reference_text
    # Decode results in the order of U-201: the first condition that holds gives the event.
    results = text[text.index("\\subsection{Decode Results}") :]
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


def test_the_effective_address_chapters(reference_text: str) -> None:
    text = reference_text
    # The compact index links each encoding to the section of its form; it has no row for a value without a form.
    gprdisp = r"\BedrockLink{bedrock:isa/EA/GPRDISP}{Register Displaced Memory}"
    # U-269: a form with a size field d has one row, and its values are those of the allowed values of d.
    assert r"\texttt{1rrrrdd} & 0x40--0x7F & \texttt{[Rn(r) + disp(d)]} & " + gprdisp in text
    assert r"\texttt{00110dd} & 0x1A--0x1B & \texttt{[abs(d)]} & " in text
    assert r"\texttt{01100dd} & 0x30--0x33 & EXT (1 byte, disp(d)) & " in text
    assert "no form}" not in text
    # A section for each form: heading from its title and autoupdate, notation with a predecrement kept whole.
    assert (
        r"\subsubsection{Extended Explicit-Segment Indexed / Postincrement}\BedrockAnchor{bedrock:isa/EA/SEGIDXPOSTINC}"
        in text
    )
    assert r"\subsubsection{Extended Explicit-Segment Indexed / Plain}\BedrockAnchor{bedrock:isa/EA/SEGIDX}" in text
    assert r"\BedrockCodeLine{\texttt{[SREG(s):Rn(b) + -{}-Rn(i) * scale + displacement]}}" in text
    assert r"\BedrockBlockField{Update:}{After use, Rn(i) increases by 1, before scaling.}" in text
    # The figure: a postincrement updates beside the value path; a predecrement feeds the updated value on.
    post = text[text.index("{Extended Explicit-Segment Indexed / Postincrement Address Generation}") :]
    assert r"(iu) {+};" in post[:2000] and r"\draw[bedrockFlowArrow] (i.south -| m) -- (m);" in post[:2000]
    pre = text[text.index("{Extended Explicit-Segment Indexed / Predecrement Address Generation}") :]
    assert r"\draw[bedrockFlowArrow] (iu) -- (m);" in pre[:2000]
    # Each profile's section is where a link to the profile goes.
    for profile in ("isa/EA", "isa/extensions/FP/FEA", "isa/extensions/VECTOR/VEA"):
        assert text.count(rf"\BedrockAnchor{{bedrock:{profile}}}") == 1
    # FEA lists the EA forms it does not use; VEA draws its autoupdate forms with its own amounts.
    fea = text[text.index(r"\subsection{FEA Profile}") :]
    assert r"\item \BedrockLink{bedrock:isa/EA/SP}{Stack Pointer Indirect} (\texttt{0011000})" in fea
    vea = text[text.index(r"\subsection{VEA Profile}") :]
    assert "After use, Rn(b) increases by VLEN/8 bytes, the bytes of the elements of one vector." in vea
    assert r"\BedrockAnchor{bedrock:isa/EA/BASEPOSTINC}" not in vea


def test_the_flags_chapter(spec: Any, reference_text: str) -> None:
    root = Path(__file__).resolve().parents[2]
    render = renderer(spec, root)
    text = reference_text
    chapter = "isa/chapters/flags/chapter.tex"
    # Manual Table 9-1: the 4-bit encoding, the name and the aliases of each condition.
    assert r"\texttt{0100} & \texttt{ULT} & \texttt{C} & " in text
    # Writers and condition takers come from every unit; ADD leaves FLAGS unchanged (manual 9.2).
    writers = render.fragment("isa/instructions", "flag_writers", chapter)
    assert r"{bedrock:isa/extensions/FP/instructions/FCMP}" in writers and "{bedrock:isa/instructions/CMP}" in writers
    assert "{bedrock:isa/instructions/ADD}" not in writers
    # ADC reads C and Jcc reads the flags of its condition; CMPJcc tests flags it computes and does not read FLAGS.
    readers = render.fragment("isa/instructions", "flag_readers", chapter)
    assert "{bedrock:isa/instructions/ADC}" in readers and "{bedrock:isa/instructions/Jcc}" in readers
    assert "{bedrock:isa/instructions/CMPJcc}" not in readers
    # U-240: the Operation shows what an instruction reads of FLAGS and FFLAGS; the page has no read field.
    assert "FLAGS Read" not in text and "FFLAGS Read" not in text
    takers = render.fragment("isa/CONDITION_CODE", "consumers", chapter)
    assert "{bedrock:isa/extensions/FP/instructions/FMOVcc}" in takers
    assert "{bedrock:isa/instructions/Jcc}" in takers and "{bedrock:isa/instructions/JMP}" not in takers


def test_the_address_translation_chapter(reference_text: str) -> None:
    text = reference_text
    # Manual 7.3-7.4: LA45 starts at L3 and sign-extends bit 44; LA56 starts at L4 and sign-extends bit 55.
    la45_row = r"\texttt{LA45} & \BedrockLink{bedrock:isa/control_registers/PTCR/TT:LA45}{\texttt{010}} & L3"
    assert la45_row + " & Bits 63..45 equal bit 44." in text
    # Manual 7.2-7.3: bits 22..14 select one of 512 entries of a 4-KiB L1 object, and an L1 leaf is 16 KiB.
    assert r"\texttt{L1} & 22..14 & 512 & 4 KiB & 13..0, 16 KiB\\" in text
    # U-239: each walk figure has the linear address bar on top and the physical address bar of an L1 leaf, PFN and
    # OFFSET, at the bottom; the linear-address fields have no figure of their own.
    assert "Linear-Address Fields" not in text
    la45 = text[text.index("{LA45 Page Walk}") : text.index("{LA56 Page Walk}")]
    la56 = text[text.index("{LA56 Page Walk}") :][:6000]

    def bars(figure: str) -> tuple[list[str], list[str]]:
        names = re.findall(r"\\BedrockFormatFieldFont,inner sep=0pt\] at \([^)]*\) \{(\w+)\}", figure)
        bits = re.findall(r"\\BedrockFormatBitPositionFont,anchor=south,inner sep=0pt\] at \([^)]*\) \{(\d+)\}", figure)
        return names, bits

    assert bars(la45) == (
        ["SIGN", "L3", "L2", "L1", "OFFSET", "PFN", "OFFSET"],
        ["63", "44", "33", "22", "13", "0", "55", "13", "0"],
    )
    assert bars(la56)[0][:2] == ["SIGN", "L4"] and bars(la56)[1][:2] == ["63", "55"]
    assert "L4 table object" not in la45 and "16 KiB L3 table object" in la45 and "T = 0: PFN" in la45
    assert "16 KiB L4 table object" in la56
    for path in (
        "isa/PAGE_TABLE",
        "isa/PAGE_TABLE#LA56",
        "isa/PAGE_TABLE#L2",
        "isa/PAGE_TABLE#LEAF",
        "isa/PAGE_TABLE#TABLE.NEXT_TABLE",
    ):
        anchors = re.findall(rf"\\Bedrock(?:Anchor|FieldRow){{{re.escape(label(path))}}}", text)
        assert len(anchors) == 1, path


def test_the_memory_model_chapter(reference_text: str) -> None:
    text = reference_text
    # Manual Table 10-2: SEQCST is code 4.
    seqcst = label("isa/MEMORY_ORDER#SEQCST")
    assert rf"\BedrockAnchor{{{seqcst}}}\texttt{{4}} & \texttt{{SEQCST}}" in text
    # Every instruction with a memory-order operand is listed, including those the manual's list leaves out.
    atomics = text[
        text.index("are atomic read-modify-write operations:") : text.index("{Atomic Memory-Order Selectors}")
    ]
    assert "{\\texttt{CMPXCHGP}}" in atomics and "{\\texttt{FETCHMAXU}}" in atomics
    assert "{\\texttt{ADD}}" not in atomics


def test_the_privileged_execution_chapter(reference_text: str) -> None:
    text = reference_text
    # The list gives every instruction that runs only in supervisor mode.
    listed = text[text.index("each instruction in this list raises") : text.index("The Privilege field of each")]
    assert "{\\texttt{ERET}}" in listed and "{\\texttt{WRCR}}" in listed
    assert "{\\texttt{ADD}}" not in listed


def test_a_caption_names_its_owner_by_the_kind_of_name(reference_text: str) -> None:
    text = reference_text
    # An architectural name comes before its kind, and a value table puts the field after it with a dot.
    assert "{PTCR Control Register Format}" in text and "{PTCR.TT Values}" in text
    assert r"{ADDRESS\_WIDTHS Leaf, TRANSLATION\_FORMATS Index Format}" in text
    # A declaration named in words is captioned by those words, and its value tables put the field after a space.
    assert "{Leaf Descriptor Format}" in text and "{Leaf Descriptor AM Values}" in text
    assert "{Bus Failure Error Code Format}" in text and "{LEAF Format}" not in text


def test_a_reference_shows_an_owner_only_when_its_name_is_architectural(reference_text: str) -> None:
    text = reference_text
    pe, pfn = label("isa/control_registers/PTCR#PE"), label("isa/PAGE_TABLE#LEAF.PFN")
    assert rf"\BedrockLink{{{pe}}}{{\texttt{{PTCR.PE}}}}" in text
    assert rf"\BedrockLink{{{pfn}}}{{\texttt{{PFN}}}}" in text
    release = label("isa/MEMORY_ORDER#RELEASE")
    assert rf"\BedrockLink{{{release}}}{{\texttt{{RELEASE}}}}" in text


def test_a_reference_in_the_owners_own_prose_shows_no_owner(spec: Any) -> None:
    render = renderer(spec, Path(__file__).resolve().parents[2])
    ptcr = spec.registry.get("isa/control_registers/PTCR")
    text, pe = r"\BedrockRef{isa/control_registers/PTCR#PE}", label("isa/control_registers/PTCR#PE")
    assert render.expand(text, ptcr.prose_files[0]) == rf"\BedrockLink{{{pe}}}{{\texttt{{PE}}}}"
    other = "isa/chapters/address_translation/chapter.tex"
    assert render.expand(text, other) == rf"\BedrockLink{{{pe}}}{{\texttt{{PTCR.PE}}}}"


def test_the_events_chapter(reference_text: str) -> None:
    text = reference_text
    # Manual Table 14-2: the class value above the 24-bit selector; an extension's event names its extension.
    assert r"\texttt{0x0000007C} & \BedrockBreakableName{MACHINE\_CHECK}" in text
    assert r"\BedrockBreakableName{FLOATING\_POINT\_EXCEPTION} (FP)" in text
    # A trap saves the following instruction.
    assert re.search(r"\{SYSTEM\\_CALL\}[^\n]*& Next instruction\\\\", text)
    # Manual Table 14-6: FRAME_SIZE is the header and the 16-byte-rounded payload in 8-byte units.
    assert r"\texttt{PAGE} & \texttt{ERROR\_CODE}, \texttt{FAULT\_EA}, \texttt{FAULT\_LINEAR} & 12\\" in text
    # Every class, event, frame type, header slot and error-code layout is a link target.
    for path in (
        "isa/event/classes/NMI",
        "isa/event/classes/EXCEPTION/VECTOR_ELEMENT_INDEX_OUT_OF_RANGE",
        "isa/event/frame_types/AUXILIARY",
        "isa/event/FRAME#FRAME_CONTROL.SAVED_DFA",
        "isa/event/FRAME#EVENT_AUX",
        "isa/event/error_codes/BUS_FAILURE_ERROR_CODE",
        "isa/event/classes/EXCEPTION/MACHINE_CHECK/MACHINE_CHECK_ERROR_CODE",
    ):
        anchors = re.findall(rf"\\Bedrock(?:Anchor|FieldRow){{{re.escape(label(path))}}}", text)
        assert len(anchors) == 1, path


def test_a_sharing_profile_has_a_section_for_its_own_form(make_tree: Any) -> None:
    tree: Tree = make_tree()
    tree.write(
        "isa/extensions/fp/ea/forms/fsp/form.yaml",
        """\
        name: FSP
        title: Stack-Pointer Short Displaced Memory
        kind: memory
        description: t
        address: {base: {register: isa/registers/SPECIAL/SP}}
        fields:
          d: {name: size, kind: size, table: isa/SIZE#SIZE_BWLQ, allowed: [W]}
        variants:
          - {encoding: "01011dd"}
        """,
    )
    tree.append("isa/extensions/fp/ea/forms/form.yaml", "fsp")
    spec = tree.load()
    text = ea.forms(renderer(spec, tree.root), spec.registry.get("isa/extensions/FP/FEA"))
    heading = r"\subsubsection{Compact Stack-Pointer Short Displaced Memory}"
    assert heading + r"\BedrockAnchor{bedrock:isa/extensions/FP/FEA/FSP}" in text
    assert r"\BedrockLink{bedrock:isa/registers/SEGMENT/SS}{\texttt{SS}}." in text
    # The one allowed value of d, W, gives the payload.
    assert r"\BedrockBlockField{Payload:}{disp16s.}" in text


def test_instruction_pages_show_no_implicit_operands_or_access_words(reference_text: str) -> None:
    text = reference_text
    pages = re.findall(r"\\begin\{BedrockInstruction\}.*?\\end\{BedrockInstruction\}", text, re.DOTALL)
    assert len(pages) > 300
    pushp = next(page for page in pages if page.startswith(r"\begin{BedrockInstruction}{PUSHP"))
    assert r"\texttt{sp}" not in pushp
    for page in pages:
        assert "Implicit operands" not in page
        assert "read and written" not in page.lower() and " & Read" not in page and " & Written" not in page
        assert not re.search(r"\\BedrockInstructionConstraint\{[^}]*\}\{[^}]*\}\{[^}]*\}\{", page)


def test_gather_and_scatter_syntax_shows_the_address_form(reference_text: str) -> None:
    text = reference_text
    assert r"\BedrockCodeLine{VGATHER.\{B|W|L|Q\} Pn, Pn, [Rn + Rn], Vn}" in text
    assert r"\BedrockCodeLine{VGATHER.L Pn, Pn, [Vn], Vn}" in text
    assert r"\BedrockCodeLine{VGATHER.\{B|W|L|Q\} Pn, Pn, [Rn + Vn * scale + <disp8s>], Vn}" in text
    assert r"\BedrockCodeLine{VSCATTER.\{B|W|L|Q\} Pn, Pn, Vn, [Rn + Vn * scale + <disp64>]}" in text
    lines = [
        line
        for line in text.splitlines()
        if line.startswith((r"\BedrockCodeLine{VGATHER", r"\BedrockCodeLine{VSCATTER"))
    ]
    assert lines and not [line for line in lines if "address" in line]


def test_stack_accesses_follow_table_8_1(spec: Any) -> None:
    from bedrock.document.execution import stack_accesses

    root = Path(__file__).resolve().parents[2]
    text = stack_accesses(renderer(spec, root), spec.base.content(INSTRUCTIONS), spec)
    # Manual Table 8-1: PUSHP writes [SP - 16, SP) with the second register at SP - 16 and the first at SP - 8.
    pushp = text[text.index("{\\texttt{PUSHP}}") :].split("\\\\")[0]
    assert r"$[\mathrm{SP} - 16, \mathrm{SP})$" in pushp
    assert r"\texttt{SECOND} at $\mathrm{SP} - 16$, \texttt{FIRST} at $\mathrm{SP} - 8$" in pushp
    # LRET reads [SP, SP + 16) with the continuation PC at SP and the return CS at SP + 8.
    lret = text[text.index("{\\texttt{LRET}}") :].split("\\\\")[0]
    assert r"$[\mathrm{SP}, \mathrm{SP} + 16)$" in lret and r"\texttt{CS} at $\mathrm{SP} + 8$" in lret
    # The event frame of ERET is not a stack record; the Events chapter lays it out.
    assert "{\\texttt{ERET}}" not in text


def test_stack_records_list_slots_from_the_lowest_address(spec: Any) -> None:
    from bedrock.document.execution import memory_pairs, stack_records

    root = Path(__file__).resolve().parents[2]
    text = stack_records(renderer(spec, root), spec.base.content(STACK_RECORDS), spec)
    # Manual Table 8-1: the second register of a pair is at the lower address; LCALL's CS is above the PC.
    assert r"Register pair record & \texttt{SECOND}: The second register of the pair.\newline \texttt{FIRST}" in text
    assert r"\texttt{CS}: The value of \BedrockLink{bedrock:isa/registers/SEGMENT/CS}{\texttt{CS}}." in text
    # Manual 8.4: the memory-memory forms are those of CMP, EXTS*, EXTZ*, MOV, MOVCU, MOVUC, MOVUU and FBND*.
    pairs = memory_pairs(renderer(spec, root), spec.base.content(INSTRUCTIONS), spec)
    assert "{\\texttt{MOVUU}}" in pairs and "{\\texttt{ADD}}" not in pairs


def test_state_records_lay_out_slots_as_manual_17(spec: Any) -> None:
    from bedrock.document.state_record import record, transfers
    from bedrock.state_record.kind import STATE_RECORDS

    root = Path(__file__).resolve().parents[2]
    render = renderer(spec, root)
    # The base user-state record is 192 bytes; GS0-GS4 start at 0x80 and FLAGS is at 0xa8.
    user = record(render, spec.registry.get("isa/state_records/USER"), spec)
    assert "The record is 192 bytes. Its alignment is 8 bytes." in user
    assert (
        r"\texttt{0x80} & \texttt{GS0}--\texttt{GS4} & 5 $\times$ 8" in user
        and r"\texttt{0xA8} & \texttt{FLAGS}" in user
    )
    # Manual 17.4: V0 at 0x40, P0 at 0x40 + 32B, the payload ends at 0x40 + 34B and pads to 64 bytes.
    vector = record(render, spec.registry.get("isa/extensions/VECTOR/state_records/USER"), spec)
    assert r"\texttt{0x40} & \texttt{V0}--\texttt{V31} & 32 $\times$ $B$" in vector
    assert r"\texttt{0x40} + $32B$ & \texttt{P0}--\texttt{P15} & 16 $\times$ $B/8$" in vector
    assert r"\texttt{0x40} + $34B$ &  & to a multiple of 64 & Padding" in vector
    # Manual 17: SAVE and RESTORE own the base user record; FSAVE and FRESTORE the floating-point record.
    table = transfers(render, spec.base.content(STATE_RECORDS), spec)
    assert "{\\texttt{FSAVE}} & \\BedrockLink{bedrock:isa/extensions/FP/instructions/FRESTORE}" in table


def _entry(text: str, name: str) -> str:
    start = text.index(rf"\begin{{BedrockInstruction}}{{{name}}}")
    return text[start : text.index(r"\end{BedrockInstruction}", start)]


def test_an_entry_shows_summary_syntax_flags_semantics_then_encodings(make_tree: Any, tmp_path: Path) -> None:
    # U-219: Summary, Operation, Assembler Syntax and the attributes, Detailed Semantics, Encodings.
    tree: Tree = make_tree(["cmp"])
    spec = tree.load()
    entry = _entry(
        write(
            reference(spec, tree.root).only([INSTRUCTION_REFERENCE]), renderer(spec, tree.root), tmp_path / "out"
        ).read_text(),
        "CMP",
    )
    parts = [
        r"\BedrockInstructionField{Summary}",
        r"\begin{BedrockSyntax}",
        r"\BedrockFlagBlock{FLAGS}",
        r"\BedrockInstructionDescriptionHeading{Detailed Semantics}",
        r"\BedrockInstructionFormsHeading",
    ]
    assert [entry.index(part) for part in parts] == sorted(entry.index(part) for part in parts)


def test_the_operation_block_is_the_sail_body_with_links_to_its_helpers(make_tree: Any, tmp_path: Path) -> None:
    # U-203, U-221, U-222: the Operation block of an instruction with an instruction.sail is its function body, after
    # the Summary, and each helper name in it links to the helper's entry. An instruction without one has no block.
    tree: Tree = make_tree(["add", "fsub", *REFERENCE_LINKS])
    (tree.root / "isa/extensions/fp/instructions/fsub/instruction.sail").unlink()
    spec = tree.load()
    text = write(
        reference(spec, tree.root).only([INSTRUCTION_REFERENCE]), renderer(spec, tree.root), tmp_path / "out"
    ).read_text()
    add, fsub = _entry(text, "ADD"), _entry(text, "FSUB")
    line = (
        r"\BedrockCodeLine{\BedrockLink{bedrock:sail/write}{write}(dst, "
        r"\BedrockLink{bedrock:sail/read_for_update}{read\_for\_update}(dst) + "
        r"\BedrockLink{bedrock:sail/read}{read}(src))}"
    )
    assert add.index(r"\BedrockInstructionField{Summary}") < add.index(line) < add.index(r"\begin{BedrockSyntax}")
    assert r"\BedrockSailEntry{bedrock:sail/write}{write}" in text
    assert "BedrockOperation" not in fsub


def test_the_sail_helpers_of_a_preview_are_the_ones_its_instructions_call(make_tree: Any, tmp_path: Path) -> None:
    # U-222, U-223: with --instruction, the Sail Helpers section shows the helpers that the named instructions call.
    tree: Tree = make_tree(["add", "jcc", *REFERENCE_LINKS])
    spec = tree.load()
    document = select(reference(spec, tree.root), spec, [], {"ADD"})
    text = write(document, renderer(spec, tree.root, {"ADD"}), tmp_path / "out").read_text()
    assert re.findall(r"\\BedrockSailEntry\{[^}]*\}\{([^}]*)\}", text) == [
        r"operand\_width",
        "operand",
        "read",
        r"read\_for\_update",
        "write",
    ]


HELPER_PROSE = "isa/chapters/instruction_reference/sail_helpers/{name}.tex"


def _sail_entry(text: str, name: str) -> str:
    start = text.index(rf"\BedrockSailEntry{{}}{{{name}}}")
    end = text.find(r"\BedrockSailEntry", start + 1)
    return text[start : end if end >= 0 else len(text)]


def test_a_generated_sail_type_shows_its_head_and_its_prose(make_tree: Any, tmp_path: Path) -> None:
    # The members of a type that the model generates from the declarations repeat those declarations (enum event
    # listed every event of the Events chapter): its entry shows the head of its definition and its prose.
    tree: Tree = make_tree(["add", *REFERENCE_LINKS])
    tree.write(HELPER_PROSE.format(name="operand"), "The operand prose.\n")
    tree.write(HELPER_PROSE.format(name="operand_width"), "The width prose.\n")
    spec = tree.load()
    document = select(reference(spec, tree.root), spec, [], {"ADD"})
    text = write(document, renderer(spec, tree.root, {"ADD"}), tmp_path / "out").read_text()
    operand = _sail_entry(text, "operand")
    assert re.findall(r"\\BedrockCodeLine\{([^\n]*)\}", operand) == [r"union operand(\textquotesingle{}n : Int)"]
    assert "The operand prose." in operand


def test_a_generated_sail_type_needs_its_prose(make_tree: Any, tmp_path: Path) -> None:
    tree: Tree = make_tree(["add", *REFERENCE_LINKS])
    tree.write(HELPER_PROSE.format(name="operand_width"), "The width prose.\n")
    (tree.root / HELPER_PROSE.format(name="operand")).unlink(missing_ok=True)
    spec = tree.load()
    document = select(reference(spec, tree.root), spec, [], {"ADD"})
    with pytest.raises(LoadError, match="the generated Sail type operand needs its prose"):
        write(document, renderer(spec, tree.root, {"ADD"}), tmp_path / "out")


def test_the_flags_legend_explains_only_the_marks_of_its_table(make_tree: Any, tmp_path: Path) -> None:
    # U-205: the legend line under the table names the marks the table shows, and each * flag has its rule line.
    tree: Tree = make_tree(["add", "cmp", "btest"])
    spec = tree.load()
    text = write(
        reference(spec, tree.root).only([INSTRUCTION_REFERENCE]), renderer(spec, tree.root), tmp_path / "out"
    ).read_text()
    cmp, btest, add = _entry(text, "CMP"), _entry(text, "BTEST"), _entry(text, "ADD")
    assert re.findall(r"\\BedrockFlagLegendItem\{([^}]*)\}", cmp) == ["*"]
    assert re.findall(r"\\BedrockFlagLegendItem\{([^}]*)\}", btest) == ["0", "*"]
    assert re.findall(r"\\BedrockFlagLine\{([^}]*)\}", cmp) == ["Z", "N", "C", "V"]
    assert re.findall(r"\\BedrockFlagLine\{([^}]*)\}", btest) == ["Z"]
    assert (
        r"{\texttt{Z} & \texttt{N} & \texttt{C} & \texttt{V}}{\texttt{*} & \texttt{0} & \texttt{0} & \texttt{0}}"
        in btest
    )
    # ADD leaves FLAGS unchanged: one line instead of the table.
    assert r"\BedrockInstructionField{FLAGS}{Not affected.}" in add and "BedrockFlagBlock" not in add


def test_copied_flags_share_the_line_of_their_source(make_tree: Any, tmp_path: Path) -> None:
    # ERET copies every field of the saved FLAGS value: one mark and one line for all the fields.
    tree: Tree = make_tree(["eret", *REFERENCE_LINKS])
    tree.write("isa/instructions/eret/semantics.tex", "ERET returns from an event.\n")
    spec = tree.load()
    text = write(
        reference(spec, tree.root).only([INSTRUCTION_REFERENCE]), renderer(spec, tree.root), tmp_path / "out"
    ).read_text()
    eret = _entry(text, "ERET")
    assert re.findall(r"\\BedrockFlagLegendItem\{([^}]*)\}", eret) == ["="]
    assert re.findall(r"\\BedrockFlagLine\{([^}]*)\}", eret) == ["Z, N, C, V"]


def test_the_fflags_block_follows_the_flags_block(make_tree: Any, tmp_path: Path) -> None:
    # U-205: an instruction that declares fflags has an FFLAGS block of the same form under its FLAGS block.
    tree: Tree = make_tree(["fadd", *REFERENCE_LINKS])
    fadd_file = "isa/extensions/fp/instructions/fadd/instruction.yaml"
    tree.write(
        fadd_file,
        re.sub(
            r"^fflags:.*\n(?:  .*\n)*",
            "fflags: {write: {NV: accrued, DZ: unchanged, OF: accrued, UF: accrued, NX: accrued},"
            " causes: {NV: invalid operation, OF: overflow, UF: underflow, NX: inexact}}\n",
            (tree.root / fadd_file).read_text(),
            count=1,
            flags=re.M,
        ),
    )
    spec = tree.load()
    fadd = _entry(
        write(
            reference(spec, tree.root).only([INSTRUCTION_REFERENCE]), renderer(spec, tree.root), tmp_path / "out"
        ).read_text(),
        "FADD",
    )
    assert fadd.index(r"\BedrockInstructionField{FLAGS}{Not affected.}") < fadd.index(r"\BedrockFlagBlock{FFLAGS}")
    assert re.findall(r"\\BedrockFlagLegendItem\{([^}]*)\}", fadd) == ["-", "+"]
    assert re.findall(r"\\BedrockFlagLine\{([^}]*)\}\{([^}]*)\}", fadd) == [
        ("NV", "invalid operation"),
        ("OF", "overflow"),
        ("UF", "underflow"),
        ("NX", "inexact"),
    ]


def test_named_instructions_alone_make_the_instruction_reference(make_tree: Any, tmp_path: Path) -> None:
    # U-223: --instruction builds the Instruction Reference chapter with only the named instructions, and the parts
    # of the extensions that have one of them.
    tree: Tree = make_tree(["add", "cmp", "fadd"])
    spec = tree.load()
    document = select(reference(spec, tree.root), spec, [], chosen_instructions(spec, ["CMP"]))
    assert document.chapters == [["isa/chapters/instruction_reference/chapter.tex"]]
    text = write(document, renderer(spec, tree.root, {"CMP"}), tmp_path / "out").read_text()
    assert r"\begin{BedrockInstruction}{CMP}" in text and r"\begin{BedrockInstruction}{ADD}" not in text
    document = select(reference(spec, tree.root), spec, [], {"FADD"})
    assert document.chapters == [
        [
            "isa/chapters/instruction_reference/chapter.tex",
            "isa/extensions/fp/chapters/instruction_reference/chapter.tex",
        ]
    ]
    with pytest.raises(LoadError, match="no instruction NOPE, nada"):
        chosen_instructions(spec, ["CMP", "NOPE", "nada"])


def test_the_summary_table_lists_each_instruction_of_the_set_in_entry_order(reference_text: str) -> None:
    section = reference_text.split(r"\begin{BedrockSummaryTable}{Base Instructions Summary}", 1)[1]
    section = section.split(r"\end{BedrockSummaryTable}", 1)[0]
    rows = re.findall(r"\\BedrockSummaryRow\{\\BedrockLink\{([^}]*)\}\{([^}]*)\}\}\{(.*)\}$", section, re.M)
    entries = re.findall(r"\\begin\{BedrockInstruction\}\{([^}]*)\}", reference_text)
    names = [name for _, name, _ in rows]
    assert names == entries[: len(names)] and "ADC" in names
    adc = next(row for row in rows if row[1] == "ADC")
    assert adc[0] == label("isa/instructions/ADC")
    assert adc[2] == "Adds source and carry-in to the destination, writes the modular sum, and updates ZNCV."
    # U-266: each instruction set opens with its own table.
    fp = reference_text.split(r"\begin{BedrockSummaryTable}{FP Instructions Summary}", 1)[1]
    fp = fp.split(r"\end{BedrockSummaryTable}", 1)[0]
    assert r"\BedrockLink{" + label("isa/extensions/FP/instructions/FADD") + "}" in fp and "{ADC}" not in fp


def test_the_summary_table_of_a_preview_lists_only_the_named_instructions(make_tree: Any, tmp_path: Path) -> None:
    tree: Tree = make_tree(["add", "cmp"])
    spec = tree.load()
    document = select(reference(spec, tree.root), spec, [], chosen_instructions(spec, ["CMP"]))
    text = write(document, renderer(spec, tree.root, {"CMP"}), tmp_path / "out").read_text()
    table = text.split(r"\begin{BedrockSummaryTable}", 1)[1].split(r"\end{BedrockSummaryTable}", 1)[0]
    assert "{CMP}" in table and "{ADD}" not in table


def test_named_chapters_and_instructions_make_one_document(make_tree: Any) -> None:
    # U-223: --chapter and --instruction together give the named chapters and the Instruction Reference chapter with
    # only the named instructions.
    tree: Tree = make_tree(["add", "cmp", "fadd"])
    spec = tree.load()
    document = select(reference(spec, tree.root), spec, ["registers"], {"CMP"})
    assert document.chapters == [
        ["isa/chapters/registers/chapter.tex"],
        ["isa/chapters/instruction_reference/chapter.tex"],
    ]


def test_the_fmovcr_page_shows_its_constants_where_its_prose_places_them(make_tree: Any, tmp_path: Path) -> None:
    # U-209: the FMOVCR page has the constant table, its value is a formula in the U-210 symbols and the Name column
    # stays; the prose of FMOVCR places the table.
    tree: Tree = make_tree(["fmovcr", *REFERENCE_LINKS])
    tree.write(
        "isa/extensions/fp/instructions/fmovcr/semantics.tex",
        "Before the table.\n"
        "\\BedrockFragment{isa/extensions/FP/instructions/FMOVCR/CONSTANT}{constants}\n"
        "After the table.\n",
    )
    spec = tree.load()
    document = select(reference(spec, tree.root), spec, [], {"FMOVCR"})
    fmovcr = _entry(write(document, renderer(spec, tree.root, {"FMOVCR"}), tmp_path / "out").read_text(), "FMOVCR")
    row = r"\texttt{0x10} & \texttt{PI} & $\pi$ & \texttt{0x40490FDB} & \texttt{0x400921FB54442D18}\\"
    assert row in fmovcr
    assert r"\texttt{EPSILON} & $\varepsilon$ &" in fmovcr
    assert fmovcr.index("Before the table.") < fmovcr.index(row) < fmovcr.index("After the table.")


def test_a_field_that_an_extension_adds_names_the_extension_in_its_meaning(make_tree: Any, tmp_path: Path) -> None:
    # User answer of 2026-11-28: no Extension column; the meaning of an added field ends with the extension name.
    # The Events chapter and its error codes link to these instructions.
    tree: Tree = make_tree(["eret", "invdcache", "movuc", "reset", "wrcr", "wrstatus"])
    spec = tree.load()
    document = reference(spec, tree.root).only(["events"])
    text = write(document, renderer(spec, tree.root), tmp_path / "out").read_text()
    assert r"{SAVED\_LANDING\_PENDING}{13}{Prior LANDING\_PENDING state. (CFI)}" in text
    assert r"{FRAME\_TYPE}{11..8}{Payload layout code. It does not classify the event.}" in text
    assert "Extension}" not in text.split(r"\section{Events}")[1]


def test_the_meaning_of_an_operand_is_its_kind_then_its_role(make_tree: Any, tmp_path: Path) -> None:
    # 2026-11-30 "근데 왜 아직도 설명 부실한 곳이 있지": a Field table row says what the operand does in the
    # instruction after its kind, in every form; the size operand shows its kind alone.
    tree: Tree = make_tree(["cmp"])
    yaml = tree.root / "isa/instructions/cmp/instruction.yaml"
    yaml.write_text(
        re.sub(
            r"^operands:\n(?:  .*\n)+",
            "operands:\n  lhs: 'The minuend, $\\\\mathtt{rhs}$ is subtracted from it.'\n  rhs: The subtrahend.\n",
            yaml.read_text(),
            count=1,
            flags=re.M,
        )
    )
    spec = tree.load()
    cmp = _entry(
        write(
            reference(spec, tree.root).only([INSTRUCTION_REFERENCE]), renderer(spec, tree.root), tmp_path / "out"
        ).read_text(),
        "CMP",
    )
    assert r"\texttt{lhs} & Rn register. The minuend, $\mathtt{rhs}$ is subtracted from it.\\" in cmp
    assert len(re.findall(r"\\texttt\{rhs\} & [^\\]*The subtrahend\.", cmp)) == 4
    assert r"\texttt{size} & Operation size: L or Q\\" in cmp


def test_prose_draws_a_format_that_no_register_uses(make_tree: Any, tmp_path: Path) -> None:
    # A value that instructions produce, such as the class bitmap of FCLASS, is a format drawn where prose calls it.
    tree: Tree = make_tree(["cmp"])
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
    spec = tree.load()
    cmp = _entry(
        write(
            reference(spec, tree.root).only([INSTRUCTION_REFERENCE]), renderer(spec, tree.root), tmp_path / "out"
        ).read_text(),
        "CMP",
    )
    assert r"\begin{BedrockListedFormatDiagram}{Probe Value Format}" in cmp
    assert r"\BedrockFieldRow{" + label("isa/registers/formats/PROBE#HIGH") + "}{HIGH}{1}{The high flag.}" in cmp


def test_chapter_listed_twice_fails(make_tree: Any) -> None:
    tree: Tree = make_tree()
    tree.replace("isa/chapters/chapter.yaml", "- terminology\n", "- terminology\n- overview\n", 1)
    with pytest.raises(LoadError, match="isa/chapters/chapter.yaml: 'overview' is listed twice"):
        reference(tree.load(), tree.root)
