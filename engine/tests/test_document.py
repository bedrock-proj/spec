"""The document generator: prose files, fragment calls and the reference it writes (without running LaTeX)."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import pytest
from conftest import Tree

from bedrock.document import ea, reference, renderer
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
    assert [files[0] for files in document.chapters[:12]] == [
        "isa/chapters/terminology/chapter.tex",
        "isa/chapters/registers/chapter.tex",
        "isa/chapters/data_formats/chapter.tex",
        "isa/chapters/control_registers/chapter.tex",
        "isa/chapters/encoding/chapter.tex",
        "isa/chapters/effective_address/chapter.tex",
        "isa/chapters/address_translation/chapter.tex",
        "isa/chapters/memory_model/chapter.tex",
        "isa/chapters/flags/chapter.tex",
        "isa/chapters/events/chapter.tex",
        "isa/chapters/cpuid/chapter.tex",
        "isa/chapters/instruction_reference/chapter.tex",
    ]
    assert document.chapters[2] == [
        "isa/chapters/data_formats/chapter.tex",
        "isa/extensions/fp/chapters/data_formats/chapter.tex",
        "isa/extensions/vector/chapters/data_formats/chapter.tex",
        "isa/extensions/vectorfp/chapters/data_formats/chapter.tex",
    ]
    assert "isa/extensions/fp/chapters/instruction_reference/chapter.tex" in document.chapters[11]
    assert ["isa/extensions/fptransa/chapters/common_model/chapter.tex"] in document.chapters
    text = write(document, renderer(spec, root), tmp_path).read_text()
    assert r"\BedrockTerm{bedrock:isa/terms/LOGICAL_PROCESSOR}{logical processor}" in text
    assert r"\BedrockAnchor{bedrock:isa/SIZE:B}\texttt{B} & Byte & 1 & \\" in text
    assert r"\BedrockFormatField{extension}{56}" in text
    assert r"\BedrockAnchor{bedrock:isa/extensions/FP/SIZE:H}\texttt{H} & Half & 2 & FP\\" in text
    assert r"\texttt{H} & binary16 & 5 & 10 & 15\\" in text
    assert r"Default NaN & \texttt{0x7E00} & \texttt{0x7FC00000} & \texttt{0x7FF8000000000000}\\" in text
    assert r"Largest positive finite & \texttt{0x7BFF} & \texttt{0x7F7FFFFF} & \texttt{0x7FEFFFFFFFFFFFFF}\\" in text
    assert r"\texttt{B} & $0$ through $255$ & $-128$ through $127$\\" in text
    assert r"\BedrockFormatRow{Q signed}{%" in text
    assert r"\BedrockFormatCallout{exponent}{5}{1}{l}" in text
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
    linked += ["lea", "seglea", "repcc", "ldp", "vgather", "vscatter", "fneg", "fmadd", "vextzq"]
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
    pages = text.index(r"\subsection{FP Instructions}")
    page = text[text.index("{bedrock:isa/extensions/FP/instructions/FADD}", pages) :]
    page = page[: page.index(r"\end{BedrockInstruction}")]
    assert page.count("Required CPUID") == 1
    page = text[text.index("{bedrock:isa/extensions/FP/instructions/FCVTD}", pages) :]
    page = page[: page.index(r"\end{BedrockInstruction}")]
    assert page.count("Required CPUID") == len(spec.registry.get("isa/extensions/FP/instructions/FCVTD").forms)


def test_an_extension_adds_a_section_to_instruction_pages(spec: Any, tmp_path: Path) -> None:
    root = Path(__file__).resolve().parents[2]
    text = write(reference(spec, root), renderer(spec, root), tmp_path).read_text()
    pages = text.index(r"\subsection{FPTRANSA Instructions}")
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
    # FP adds FFLAGS and FSTATUS to the base state registers: they show in the state table with their extension.
    state = text.index(r"\begin{BedrockRegisterTableWithExtension}{State Registers}")
    fflags = text.index(r"\BedrockAnchor{bedrock:isa/registers/STATE/FFLAGS}")
    assert state < fflags < text.index(r"\end{BedrockRegisterTableWithExtension}", state)
    assert r"{FFLAGS}{\texttt{0}}{FP}" in text
    assert r"These registers are part of the FP extension." in text
    assert r"\section{FP Registers}" not in text
    assert r"\BedrockValueRow{bedrock:isa/registers/STATE/FSTATUS/RM:NEAREST_EVEN}" in text
    assert r"\BedrockAnchor{bedrock:isa/registers/PERFORMANCE/CYCLE}" in text


def test_the_cpuid_chapters(spec: Any, tmp_path: Path) -> None:
    root = Path(__file__).resolve().parents[2]
    text = write(reference(spec, root), renderer(spec, root), tmp_path).read_text()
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
    # SET is condition 0 in the bits where SETcc takes the conditions 2 through 15.
    assert shown["1000000000....", ""] == "SET" and shown["100000cccc....", r"\texttt{c}: 2--15"] == "SETcc"


def test_the_effective_address_chapters(spec: Any, tmp_path: Path) -> None:
    root = Path(__file__).resolve().parents[2]
    text = write(reference(spec, root), renderer(spec, root), tmp_path).read_text()
    # The compact index links each encoding to the section of its form, and joins the values no form takes.
    gprdisp = r"\BedrockLink{bedrock:isa/EA/GPRDISP}{Register Displaced Memory}"
    assert r"\texttt{001rrrr} & 0x10--0x1F & \texttt{[Rn(r) + disp8s]} & " + gprdisp in text
    assert r"  & 0x60--0x6F & \multicolumn{2}{l}{no form}\\" in text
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
    assert r"\item \BedrockLink{bedrock:isa/EA/SP}{Stack Pointer Indirect} (\texttt{1011000})" in fea
    vea = text[text.index(r"\subsection{VEA Profile}") :]
    assert "After use, Rn(b) increases by VLEN/8 bytes, the length of one vector register." in vea
    assert r"\BedrockAnchor{bedrock:isa/EA/BASEPOSTINC}" not in vea


def test_the_flags_chapter(spec: Any, tmp_path: Path) -> None:
    root = Path(__file__).resolve().parents[2]
    text = write(reference(spec, root), renderer(spec, root), tmp_path).read_text()
    # Manual Table 9-1: the 4-bit encoding, the name and the aliases of each condition.
    assert r"\texttt{0100} & \texttt{ULT} & \texttt{C} & " in text
    # Writers and condition takers come from every unit; ADD leaves FLAGS unchanged (manual 9.2).
    writers = text[text.index("These instructions write FLAGS:") : text.index(r"\subsubsection{Flags of an Integer")]
    assert r"{bedrock:isa/extensions/FP/instructions/FCMP}" in writers and "{bedrock:isa/instructions/CMP}" in writers
    assert "{bedrock:isa/instructions/ADD}" not in writers
    takers = text[text.index("These instructions have a condition operand:") :][:3000]
    assert "{bedrock:isa/extensions/FP/instructions/FMOVcc}" in takers
    assert "{bedrock:isa/instructions/Jcc}" in takers and "{bedrock:isa/instructions/JMP}" not in takers


def test_the_address_translation_chapter(spec: Any, tmp_path: Path) -> None:
    root = Path(__file__).resolve().parents[2]
    text = write(reference(spec, root), renderer(spec, root), tmp_path).read_text()
    # Manual 7.3-7.4: LA45 starts at L3 and sign-extends bit 44; LA56 starts at L4 and sign-extends bit 55.
    la45_row = r"\texttt{LA45} & \BedrockLink{bedrock:isa/control_registers/PTCR/TT:LA45}{\texttt{010}} & L3"
    assert la45_row + " & Bits 63..45 equal bit 44." in text
    assert r"\BedrockFormatRow{LA45 linear address[63..0]}" in text and r"\BedrockFormatField{SIGN}{19}" in text
    # Manual 7.2-7.3: bits 22..14 select one of 512 entries of a 4-KiB L1 object, and an L1 leaf is 16 KiB.
    assert r"\texttt{L1} & 22..14 & 512 & 4 KiB & 13..0, 16 KiB\\" in text
    # The LA45 walk has no L4 table object; the LA56 walk has one.
    la45 = text[text.index("{LA45 Page Walk}") : text.index("{LA56 Page Walk}")]
    assert "L4 table object" not in la45 and "16 KiB L3 table object" in la45
    assert "16 KiB L4 table object" in text[text.index("{LA56 Page Walk}") :]
    for path in (
        "isa/PAGE_TABLE",
        "isa/PAGE_TABLE#LA56",
        "isa/PAGE_TABLE#L2",
        "isa/PAGE_TABLE#LEAF",
        "isa/PAGE_TABLE#TABLE.NEXT_TABLE",
    ):
        anchors = re.findall(rf"\\Bedrock(?:Anchor|FieldRow){{{re.escape(label(path))}}}", text)
        assert len(anchors) == 1, path


def test_the_memory_model_chapter(spec: Any, tmp_path: Path) -> None:
    root = Path(__file__).resolve().parents[2]
    text = write(reference(spec, root), renderer(spec, root), tmp_path).read_text()
    # Manual Table 10-2: SEQCST is code 4.
    seqcst = label("isa/MEMORY_ORDER#SEQCST")
    assert rf"\BedrockAnchor{{{seqcst}}}\texttt{{4}} & \texttt{{SEQCST}}" in text
    # Every instruction with a memory-order operand is listed, including those the manual's list leaves out.
    atomics = text[
        text.index("are atomic read-modify-write operations:") : text.index("{Atomic Memory-Order Selectors}")
    ]
    assert "{\\texttt{CMPXCHGP}}" in atomics and "{\\texttt{FETCHMAXU}}" in atomics
    assert "{\\texttt{ADD}}" not in atomics


def test_a_caption_names_its_owner_by_the_kind_of_name(spec: Any, tmp_path: Path) -> None:
    root = Path(__file__).resolve().parents[2]
    text = write(reference(spec, root), renderer(spec, root), tmp_path).read_text()
    # An architectural name comes before its kind, and a value table puts the field after it with a dot.
    assert "{PTCR Control Register Format}" in text and "{PTCR.TT Values}" in text
    assert r"{ADDRESS\_WIDTHS Leaf, TRANSLATION\_FORMATS Index Format}" in text
    # A declaration named in words is captioned by those words, and its value tables put the field after a space.
    assert "{Leaf Descriptor Format}" in text and "{Leaf Descriptor AM Values}" in text
    assert "{Bus Failure Error Code Format}" in text and "{LEAF Format}" not in text


def test_a_reference_shows_an_owner_only_when_its_name_is_architectural(spec: Any, tmp_path: Path) -> None:
    root = Path(__file__).resolve().parents[2]
    text = write(reference(spec, root), renderer(spec, root), tmp_path).read_text()
    pe, pfn = label("isa/control_registers/PTCR#PE"), label("isa/PAGE_TABLE#LEAF.PFN")
    assert rf"\BedrockLink{{{pe}}}{{\texttt{{PTCR.PE}}}}" in text
    assert rf"\BedrockLink{{{pfn}}}{{\texttt{{PFN}}}}" in text
    release = label("isa/MEMORY_ORDER#RELEASE")
    assert rf"\BedrockLink{{{release}}}{{\texttt{{RELEASE}}}}" in text


def test_the_events_chapter(spec: Any, tmp_path: Path) -> None:
    root = Path(__file__).resolve().parents[2]
    text = write(reference(spec, root), renderer(spec, root), tmp_path).read_text()
    # Manual Table 14-2: the class value above the 24-bit selector; an extension's event names its extension.
    assert r"\texttt{0x0000007C} & \BedrockBreakableName{MACHINE\_CHECK}" in text
    assert r"\BedrockBreakableName{FLOATING\_POINT\_EXCEPTION} (FP)" in text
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
        variants:
          - {encoding: "1101100", payload: {bits: 16, signed: true}}
        """,
    )
    tree.append("isa/extensions/fp/ea/forms/form.yaml", "fsp")
    spec = tree.load()
    text = ea.forms(renderer(spec, tree.root), spec.registry.get("isa/extensions/FP/FEA"))
    heading = r"\subsubsection{Compact Stack-Pointer Short Displaced Memory}"
    assert heading + r"\BedrockAnchor{bedrock:isa/extensions/FP/FEA/FSP}" in text
    assert r"\BedrockLink{bedrock:isa/registers/SEGMENT/SS}{\texttt{SS}}." in text
