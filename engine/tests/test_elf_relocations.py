from __future__ import annotations

from functools import cache
from pathlib import Path

import pytest
from elf_tree import SPEC, elf_tree, replace

from bedrock.elf.abi import ElfSpec, load_elf
from bedrock.elf.relocation.kind import RELOCATIONS, default_relocations
from bedrock.errors import LoadError


@cache
def spec() -> ElfSpec:
    return load_elf(SPEC)


def test_table_of_the_source() -> None:
    relocations = spec().content(RELOCATIONS)
    assert relocations is not None
    assert [relocation.number for relocation in relocations] == list(range(45))
    found = {relocation.name: relocation for relocation in relocations}
    pcrel = found["R_BEDROCK_PCREL32S"]
    assert (pcrel.number, pcrel.bits, pcrel.signed, pcrel.notation) == (15, 32, True, "pcrel32s")
    assert found["R_BEDROCK_TLSDESC"].bits == 128
    assert found["R_BEDROCK_JUMP_SLOT"].notation is None


def test_default_of_a_32_bit_call() -> None:
    relocations = spec().content(RELOCATIONS)
    assert relocations is not None
    defaults = default_relocations(spec().registry, relocations)
    assert defaults["isa/instructions/CALL", 32].name == "R_BEDROCK_CALL32S"
    assert defaults["isa/instructions/JMP", 32].name == "R_BEDROCK_BRDISP32S"
    assert defaults["isa/EA/PCDISP", 32].name == "R_BEDROCK_PCREL32S"


def test_default_of_a_32_bit_data_word() -> None:
    relocations = spec().content(RELOCATIONS)
    assert relocations is not None
    assert default_relocations(spec().registry, relocations)["data", 32].name == "R_BEDROCK_ABS32S"


def _fails(tmp_path: Path, file: str, old: str, new: str, match: str) -> None:
    root = elf_tree(tmp_path)
    replace(root / "elf/relocations" / file / "relocation.yaml", old, new)
    with pytest.raises(LoadError, match=match):
        load_elf(root)


def test_number_twice(tmp_path: Path) -> None:
    _fails(tmp_path, "pcrel16s", "number: 14", "number: 15", "0xf")


def test_unknown_name(tmp_path: Path) -> None:
    _fails(tmp_path, "abs64", '"symbol + addend"', '"symbol + offset"', "offset")


def test_multiplication(tmp_path: Path) -> None:
    _fails(tmp_path, "abs64", '"symbol + addend"', '"symbol * 2"', "only \\+ and -")


def test_function_arguments(tmp_path: Path) -> None:
    _fails(tmp_path, "got64", '"got(symbol) + addend"', '"got(symbol, addend)"', "got takes 1")


def test_form_without_the_width(tmp_path: Path) -> None:
    _fails(tmp_path, "disp8s", "  - {form: isa/EA/EXT}", "  - {form: isa/EA/ABS}", "isa/EA/ABS has no 8-bit field")


def test_instruction_without_the_width(tmp_path: Path) -> None:
    _fails(
        tmp_path,
        "brdisp32s",
        "      - isa/instructions/Jcc\n",
        "      - isa/instructions/Jcc\n      - isa/instructions/CMPJcc\n",
        "CMPJcc has no 32-bit field",
    )


def test_two_defaults_for_one_field(tmp_path: Path) -> None:
    _fails(
        tmp_path,
        "gotpcrel32s",
        '"got(symbol) + addend - place"',
        '"symbol + addend - place"',
        "also the relocation of a 32-bit field of isa/EA/PCDISP",
    )


def test_notation_of_another_name(tmp_path: Path) -> None:
    _fails(tmp_path, "abs64", "notation: abs64", "notation: abs32s", "notation of R_BEDROCK_ABS64 is abs64")
