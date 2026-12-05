"""The ELF ABI document as the generator writes it (elf-abi/document), and a preview build."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path as FsPath

import pytest

from bedrock.declaration.error import LoadError
from bedrock.elf.document import TEMPLATE_ROOT, render_document, write_document
from bedrock.elf.specification import ElfAbi
from bedrock.latex.build import preview
from bedrock.latex.environment import latex_environment
from bedrock.latex.fragment import FragmentExpander
from bedrock.template import TemplateResolver

SPEC_ROOT = FsPath(__file__).resolve().parents[3]


@pytest.fixture(scope="module")
def main_tex(elf: ElfAbi) -> str:
    return render_document(elf)


def _row(main_tex: str, anchor: str) -> str:
    return next(line for line in main_tex.splitlines() if f"\\BedrockAnchor{{bedrock:{anchor}}}" in line)


def test_isa_declaration_shows_its_name_without_a_link(main_tex: str) -> None:
    assert r"\BedrockDeclCode{GS0}" in main_tex
    assert "bedrock:isa/registers/SEGMENT/GS0" not in main_tex


def test_elf_declaration_is_a_link(main_tex: str) -> None:
    assert r"\BedrockDeclCodeLink{bedrock:elf/relocations/R_BEDROCK_CALL32S}{R\_BEDROCK\_CALL32S}" in main_tex


def test_terminology_has_only_elf_terms(main_tex: str) -> None:
    assert r"\BedrockTerm{bedrock:elf/terms/PRE_SEGMENT_VIRTUAL_ADDRESS}{pre-segment virtual address}" in main_tex
    assert r"\BedrockTerm{bedrock:isa/terms/" not in main_tex


def test_calculation_is_math(main_tex: str) -> None:
    # elf-abi/relocations: the PC-relative row shows symbol + addend - place as math.
    row = _row(main_tex, "elf/relocations/R_BEDROCK_PCREL32S")
    expected = r"\BedrockRelocExpr{\BedrockRelocVar{symbol} + \BedrockRelocVar{addend} - \BedrockRelocVar{place}}"
    assert expected in row
    got = _row(main_tex, "elf/relocations/R_BEDROCK_GOTPCREL32S")
    assert r"\BedrockRelocFunc{got}{\BedrockRelocVar{symbol}} + " in got


def test_field_and_overflow_words(main_tex: str) -> None:
    assert "& 8-bit unsigned & wraps &" in _row(main_tex, "elf/relocations/R_BEDROCK_ADD8")
    assert "& size of the symbol & none &" in _row(main_tex, "elf/relocations/R_BEDROCK_COPY")
    assert "& none & none &" in _row(main_tex, "elf/relocations/R_BEDROCK_NONE")


def test_relocation_number_comes_from_the_declaration(changed: Callable[..., ElfAbi]) -> None:
    loaded = changed(("elf/relocations/plt64/relocation.yaml", "number: 33", "number: 99"))
    assert r"\BedrockAnchor{bedrock:elf/relocations/R_BEDROCK_PLT64}99 &" in render_document(loaded)


def test_sentences_come_from_the_declaration(changed: Callable[..., ElfAbi]) -> None:
    words = "elf/words.yaml"
    loaded = changed(
        (words, '"The entries take {bytes} bytes', '"The {bytes} bytes of the entries'),
        (words, '"The table gives the bits of {properties}."', '"Bits of {properties}."'),
    )
    text = render_document(loaded)
    assert r"\BedrockAnchor{bedrock:elf/GOT}The 24 bytes of the entries and are 8-byte aligned." in text
    assert r"Bits of \BedrockBreakableName{GNU\_PROPERTY\_BEDROCK\_FEATURE\_1\_AND}." in text


def test_entry_state_row(main_tex: str) -> None:
    assert r"Entry stack & \BedrockDeclCode{SP}, 16-byte aligned, readable and writable\\" in main_tex
    assert r"Segment contexts & \BedrockDeclCode{CS}, \BedrockDeclCode{DS}, \BedrockDeclCode{SS}\\" in main_tex


def test_identification_gives_both_os_abi_values(main_tex: str) -> None:
    assert r"\texttt{EI\_OSABI} & \texttt{ELFOSABI\_NONE} or \texttt{ELFOSABI\_GNU}\\" in main_tex


def test_plt_rows(main_tex: str) -> None:
    assert r"\texttt{+0x03} & 8 bytes & \texttt{disp64} field of" in main_tex
    assert r"\texttt{+0x0b} & \texttt{01} $\times$ 21 & \texttt{NOP} padding\\" in main_tex


def test_got_entry_offset(main_tex: str) -> None:
    assert r"2 & \texttt{+0x10} & \BedrockBreakableName{reserved} & Zero.\\" in main_tex


def test_tls_relaxation_shows_the_statement_with_its_length(main_tex: str) -> None:
    assert r"\texttt{LEN 10, MOV.Q variable@tls\_offset32s, R0}" in main_tex


def test_dwarf_rows(main_tex: str) -> None:
    assert (
        r"64--95 & \BedrockDeclCode{V0}--\BedrockDeclCode{V31} & \BedrockDeclCode{VECTOR} extension present\\"
        in main_tex
    )
    assert r"17 & \BedrockDeclCode{PC} & assigned; CIE return-address register\\" in main_tex
    assert r"69632 and greater & none & reserved\\" in main_tex


def test_code_model_details(main_tex: str) -> None:
    assert r"\subsection{Medium Model Details}\label{bedrock-section:code_models:medium-model-details}" in main_tex


def test_fragment_of_another_declaration(elf: ElfAbi) -> None:
    resolver = TemplateResolver(latex_environment([TEMPLATE_ROOT]), (("bedrock.elf", TEMPLATE_ROOT),))
    expander = FragmentExpander(elf, resolver)
    with pytest.raises(LoadError, match="no macro 'entries'"):
        expander.render_fragment("elf/TCB", "entries", "test")


def test_preview_of_one_chapter(elf: ElfAbi, tmp_path: FsPath) -> None:
    # elf-abi/document: --chapter relocations builds a PDF with only the Relocations chapter.
    main = write_document(elf, tmp_path, chapters=["relocations"])
    text = main.read_text(encoding="utf-8")
    assert r"\section{Relocations}" in text and r"\section{Dynamic Linking}" not in text
    assert preview(main, SPEC_ROOT / "style").is_file()
