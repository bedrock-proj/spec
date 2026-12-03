"""The ELF ABI document as the generator writes it (without running LaTeX)."""

from __future__ import annotations

from pathlib import Path

import pytest
from elf_tree import SPEC, elf_tree, replace

from bedrock.elf.abi import load_elf
from bedrock.elf.document import reference, renderer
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
