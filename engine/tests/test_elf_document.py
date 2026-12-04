"""The ELF ABI document as the generator writes it (without running LaTeX)."""

from __future__ import annotations

from pathlib import Path

import pytest
from elf_tree import SPEC, elf_tree, replace

from bedrock.collection import Collection
from bedrock.elf.abi import load_elf
from bedrock.elf.document import loading, property, reference, relocation, renderer
from bedrock.elf.loading import EntryPointRules, EntryState
from bedrock.elf.property import ProgramProperties
from bedrock.elf.relocation.kind import RELOCATIONS
from bedrock.elf.relocation.words import RelocationWords
from bedrock.errors import LoadError
from bedrock.generator.document import write


def _main(root: Path, output: Path) -> str:
    spec = load_elf(root)
    return write(reference(spec, root), renderer(spec, root), output).read_text()


@pytest.fixture(scope="module")
def main_tex(tmp_path_factory: pytest.TempPathFactory) -> str:
    return _main(SPEC, tmp_path_factory.mktemp("elf"))


def test_chapter_order() -> None:
    chapters = [Path(files[0]).parent.name for files in reference(load_elf(SPEC), SPEC).chapters]
    assert chapters.index("sections_and_symbols") < chapters.index("relocations") < chapters.index("dynamic_linking")


def test_isa_declaration_shows_its_name_without_an_anchor(main_tex: str) -> None:
    assert r"\BedrockLink{bedrock:isa/registers/SEGMENT/GS0}{\texttt{GS0}}" in main_tex
    assert r"\BedrockAnchor{bedrock:isa/registers/SEGMENT/GS0}" not in main_tex


def test_terminology_has_only_elf_terms(main_tex: str) -> None:
    assert r"\BedrockTerm{bedrock:elf/terms/PRE_SEGMENT_VIRTUAL_ADDRESS}{pre-segment virtual address}" in main_tex
    assert r"\BedrockTerm{bedrock:isa/terms/" not in main_tex


def test_calculation_is_math(main_tex: str) -> None:
    row = next(line for line in main_tex.splitlines() if "R\\_BEDROCK\\_PCREL32S}" in line and "BedrockAnchor" in line)
    assert r"$\mathit{symbol} + \mathit{addend} - \mathit{place}$" in row


def test_relocation_number_comes_from_the_declaration(tmp_path: Path) -> None:
    root = elf_tree(tmp_path / "tree")
    replace(root / "elf/relocations/plt64/relocation.yaml", "number: 33", "number: 99")
    main = _main(root, tmp_path / "out")
    assert r"\BedrockAnchor{bedrock:elf/relocations/R_BEDROCK_PLT64}99 &" in main


def test_entry_point_image_shows_its_declared_words(tmp_path: Path) -> None:
    root = elf_tree(tmp_path)
    replace(root / "elf/entry_point.yaml", '{description: "shared object"}', '{description: "shared library"}')
    spec = load_elf(root)
    rules = spec.registry.get("elf/ENTRY_POINT")
    assert isinstance(rules, EntryPointRules)
    text = loading.entry_point(renderer(spec, root), rules)
    assert r"\texttt{ET\_DYN} & shared library & 0\\" in text


def test_entry_state_row_shows_its_declared_name_and_words(tmp_path: Path) -> None:
    root = elf_tree(tmp_path)
    replace(root / "elf/entry_state.yaml", 'name: "Entry PC"', 'name: "Entry program counter"')
    replace(root / "elf/entry_state.yaml", "the run-time entry address", "the run-time entry")
    spec = load_elf(root)
    state = spec.registry.get("elf/ENTRY_STATE")
    assert isinstance(state, EntryState)
    text = loading.entry_state(renderer(spec, root), state)
    assert r"Entry program counter & \texttt{PC}, the run-time entry\\" in text


def test_relocation_tables_show_the_declared_words(tmp_path: Path) -> None:
    root = elf_tree(tmp_path)
    words = root / "elf/relocation_words.yaml"
    replace(words, '{description: "target operand"}', '{description: "branch target"}')
    replace(words, '{description: "payload"}', '{description: "payload field"}')
    replace(words, '{description: "size of the symbol"}', '{description: "symbol size"}')
    replace(words, '{description: "wraps"}', '{description: "keeps the low bits"}')
    spec = load_elf(root)
    relocations = spec.content(RELOCATIONS)
    assert relocations is not None
    found = {relocation.name: relocation for relocation in relocations}
    words_of = spec.registry.get("elf/RELOCATION_WORDS", RelocationWords)
    render = renderer(spec, root)
    used = relocation.use(render, Collection((found["R_BEDROCK_BRDISP8S"], found["R_BEDROCK_DISP8S"]), ()), words_of)
    assert r"branch target of \texttt{JMP}, \texttt{Jcc}" in used
    assert r"\texttt{GPRDISP} payload field" in used
    typed = relocation.types(render, Collection((found["R_BEDROCK_COPY"], found["R_BEDROCK_ADD8"]), ()), words_of)
    assert "& symbol size & none &" in typed
    assert "& 8-bit unsigned & keeps the low bits &" in typed


def test_relocation_place_of_an_operand_kind_without_words(tmp_path: Path) -> None:
    root = elf_tree(tmp_path)
    replace(root / "elf/relocation_words.yaml", '    relative_target: {description: "target operand"}\n', "")
    with pytest.raises(LoadError, match="the relocation words name no operand of kind relative_target"):
        load_elf(root)


def test_property_types_show_the_declared_merge_rule(tmp_path: Path) -> None:
    root = elf_tree(tmp_path)
    replace(root / "elf/properties.yaml", '{description: "OR-AND"}', '{description: "OR, then AND"}')
    spec = load_elf(root)
    text = property.types(renderer(spec, root), spec.registry.get("elf/PROPERTIES", ProgramProperties))
    assert r"\texttt{GNU\_PROPERTY\_BEDROCK\_ISA\_1\_USED} & \texttt{0xc0000002} & OR, then AND &" in text


def test_tls_relaxation_shows_the_statement_with_its_length(main_tex: str) -> None:
    assert r"\texttt{LEN 10, MOV.Q variable@tls\_offset32s, R0}" in main_tex
