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
    assert [relocation.number for relocation in relocations] == list(range(69))
    found = {relocation.name: relocation for relocation in relocations}
    pcrel = found["R_BEDROCK_PCREL32S"]
    assert (pcrel.number, pcrel.bits, pcrel.signed, pcrel.notation) == (15, 32, True, "pcrel32s")
    assert found["R_BEDROCK_TLSDESC"].bits == 128
    assert found["R_BEDROCK_JUMP_SLOT"].notation is None


def test_relaxation_relocations() -> None:
    relocations = spec().content(RELOCATIONS)
    assert relocations is not None
    found = {relocation.name: relocation for relocation in relocations}
    assert (found["R_BEDROCK_RELAX"].number, found["R_BEDROCK_ALIGN"].number) == (52, 53)
    assert (found["R_BEDROCK_SUB6"].number, found["R_BEDROCK_SUB6"].bits) == (62, 6)
    assert (found["R_BEDROCK_SUB_ULEB128"].number, found["R_BEDROCK_SUB_ULEB128"].bits) == (68, "uleb128")
    assert found["R_BEDROCK_ADD64"].notation is None


def test_default_of_a_32_bit_call() -> None:
    relocations = spec().content(RELOCATIONS)
    assert relocations is not None
    defaults = default_relocations(spec().registry, relocations)
    assert defaults["isa/instructions/CALL", 32, True].name == "R_BEDROCK_CALL32S"
    assert defaults["isa/instructions/JMP", 32, True].name == "R_BEDROCK_BRDISP32S"
    assert defaults["isa/EA/PCDISP", 32, True].name == "R_BEDROCK_PCREL32S"


def test_default_of_a_32_bit_data_word() -> None:
    relocations = spec().content(RELOCATIONS)
    assert relocations is not None
    assert default_relocations(spec().registry, relocations)["data", 32, False].name == "R_BEDROCK_ABS32S"


def test_default_follows_whether_the_instruction_adds_the_field_to_its_address(tmp_path: Path) -> None:
    root = elf_tree(tmp_path)
    relocations = root / "elf/relocations"
    # An absolute and a relative relocation of 32 bits with each other's places.
    replace(relocations / "imm32s/relocation.yaml", "  - {form: isa/EA/IMM}\n", RELATIVE_PLACES)
    replace(relocations / "pcrel32s/relocation.yaml", "  - data\n", "  - data\n  - {operand: immediate}\n")
    loaded = load_elf(root)
    content = loaded.content(RELOCATIONS)
    assert content is not None
    defaults = default_relocations(loaded.registry, content)
    # Relocations chapter: symbol + addend in an absolute field, symbol + addend - place in a field that the
    # instruction adds to its own address.
    assert defaults["isa/instructions/ADD", 32, False].name == "R_BEDROCK_IMM32S"
    assert defaults["isa/instructions/CALL", 32, True].name == "R_BEDROCK_CALL32S"
    assert defaults["isa/EA/PCDISP", 32, True].name == "R_BEDROCK_PCREL32S"


RELATIVE_PLACES = "  - {form: isa/EA/IMM}\n  - {operand: relative_target}\n  - {form: isa/EA/PCDISP}\n"


def test_operand_kind_that_no_unit_contributes(tmp_path: Path) -> None:
    _fails(tmp_path, "imm32s", "{operand: immediate}", "{operand: immediates}", "operand kind 'immediates' is not one")


def test_no_default_for_a_label_assignment(tmp_path: Path) -> None:
    _fails(tmp_path, "set32", "places:", "notation: set32\nplaces:", "also the relocation of a 32-bit field of data")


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
    _fails(
        tmp_path, "disp8s", "  - {form: isa/EA/EXT}", "  - {form: isa/EA/ABS}", "isa/EA/ABS payload has no 8-bit field"
    )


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


def test_value_called_as_a_function(tmp_path: Path) -> None:
    _fails(
        tmp_path,
        "image_rel64",
        '"symbol + addend - image_base"',
        '"image_base(symbol)"',
        "image_base is not a function",
    )


def test_six_bit_field_in_an_instruction(tmp_path: Path) -> None:
    _fails(
        tmp_path,
        "sub6",
        "  - data",
        "  - {operand: immediate}",
        "immediate operand of any instruction has no 6-bit field",
    )


def test_uleb128_field_in_an_instruction(tmp_path: Path) -> None:
    _fails(tmp_path, "set_uleb128", "  - data", "  - {form: isa/EA/IMM}", "isa/EA/IMM payload has no ULEB128 field")


def test_place_of_another_relocation_with_a_field(tmp_path: Path) -> None:
    _fails(
        tmp_path, "abs32s", "  - data", "  - relocation", "place of the relocation that it marks has no 32-bit field"
    )
