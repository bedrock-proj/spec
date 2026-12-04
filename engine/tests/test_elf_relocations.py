from __future__ import annotations

import pytest
from conftest import ElfTree, replace

from bedrock.elf.abi import ElfSpec
from bedrock.elf.relocation.kind import RELOCATIONS, default_relocations
from bedrock.errors import LoadError


def test_table_of_the_source(elf_spec: ElfSpec) -> None:
    relocations = elf_spec.content(RELOCATIONS)
    assert relocations is not None
    assert [relocation.number for relocation in relocations] == list(range(69))
    found = {relocation.name: relocation for relocation in relocations}
    pcrel = found["R_BEDROCK_PCREL32S"]
    assert (pcrel.number, pcrel.bits, pcrel.signed, pcrel.notation) == (15, 32, True, "pcrel32s")
    assert found["R_BEDROCK_TLSDESC"].bits == 128
    assert found["R_BEDROCK_JUMP_SLOT"].notation is None


def test_relaxation_relocations(elf_spec: ElfSpec) -> None:
    relocations = elf_spec.content(RELOCATIONS)
    assert relocations is not None
    found = {relocation.name: relocation for relocation in relocations}
    assert (found["R_BEDROCK_RELAX"].number, found["R_BEDROCK_ALIGN"].number) == (52, 53)
    assert (found["R_BEDROCK_SUB6"].number, found["R_BEDROCK_SUB6"].bits) == (62, 6)
    assert (found["R_BEDROCK_SUB_ULEB128"].number, found["R_BEDROCK_SUB_ULEB128"].bits) == (68, "uleb128")
    assert found["R_BEDROCK_ADD64"].notation is None


def test_default_of_a_32_bit_call(elf_spec: ElfSpec) -> None:
    relocations = elf_spec.content(RELOCATIONS)
    assert relocations is not None
    defaults = default_relocations(elf_spec.registry, relocations)
    assert defaults["isa/instructions/CALL", 32, True].name == "R_BEDROCK_CALL32S"
    assert defaults["isa/instructions/JMP", 32, True].name == "R_BEDROCK_BRDISP32S"
    assert defaults["isa/EA/PCDISP", 32, True].name == "R_BEDROCK_PCREL32S"


def test_default_of_a_32_bit_data_word(elf_spec: ElfSpec) -> None:
    relocations = elf_spec.content(RELOCATIONS)
    assert relocations is not None
    assert default_relocations(elf_spec.registry, relocations)["data", 32, False].name == "R_BEDROCK_ABS32S"


def test_default_follows_whether_the_instruction_adds_the_field_to_its_address(elf_tree: ElfTree) -> None:
    root = elf_tree.root
    relocations = root / "elf/relocations"
    # An absolute and a relative relocation of 32 bits with each other's places.
    replace(relocations / "imm32s/relocation.yaml", "  - {form: isa/EA/IMM}\n", RELATIVE_PLACES)
    replace(relocations / "pcrel32s/relocation.yaml", "  - data\n", "  - data\n  - {operand: immediate}\n")
    loaded = elf_tree.load()
    content = loaded.content(RELOCATIONS)
    assert content is not None
    defaults = default_relocations(loaded.registry, content)
    # Relocations chapter: symbol + addend in an absolute field, symbol + addend - place in a field that the
    # instruction adds to its own address.
    assert defaults["isa/instructions/ADD", 32, False].name == "R_BEDROCK_IMM32S"
    assert defaults["isa/instructions/CALL", 32, True].name == "R_BEDROCK_CALL32S"
    assert defaults["isa/EA/PCDISP", 32, True].name == "R_BEDROCK_PCREL32S"


RELATIVE_PLACES = "  - {form: isa/EA/IMM}\n  - {operand: relative_target}\n  - {form: isa/EA/PCDISP}\n"


def test_operand_kind_that_no_unit_contributes(elf_tree: ElfTree) -> None:
    _fails(elf_tree, "imm32s", "{operand: immediate}", "{operand: immediates}", "operand kind 'immediates' is not one")


def test_no_default_for_a_label_assignment(elf_tree: ElfTree) -> None:
    _fails(elf_tree, "set32", "places:", "notation: set32\nplaces:", "also the relocation of a 32-bit field of data")


def _fails(elf_tree: ElfTree, file: str, old: str, new: str, match: str) -> None:
    root = elf_tree.root
    replace(root / "elf/relocations" / file / "relocation.yaml", old, new)
    with pytest.raises(LoadError, match=match):
        elf_tree.load()


def test_number_twice(elf_tree: ElfTree) -> None:
    _fails(elf_tree, "pcrel16s", "number: 14", "number: 15", "0xf")


def test_unknown_name(elf_tree: ElfTree) -> None:
    _fails(elf_tree, "abs64", '"symbol + addend"', '"symbol + offset"', "offset")


def test_multiplication(elf_tree: ElfTree) -> None:
    _fails(elf_tree, "abs64", '"symbol + addend"', '"symbol * 2"', "only \\+ and -")


def test_function_arguments(elf_tree: ElfTree) -> None:
    _fails(elf_tree, "got64", '"got(symbol) + addend"', '"got(symbol, addend)"', "got takes 1")


def test_form_without_the_width(elf_tree: ElfTree) -> None:
    _fails(
        elf_tree, "disp8s", "  - {form: isa/EA/EXT}", "  - {form: isa/EA/ABS}", "isa/EA/ABS payload has no 8-bit field"
    )


def test_instruction_without_the_width(elf_tree: ElfTree) -> None:
    _fails(
        elf_tree,
        "brdisp32s",
        "      - isa/instructions/Jcc\n",
        "      - isa/instructions/Jcc\n      - isa/instructions/CMPJcc\n",
        "CMPJcc has no 32-bit field",
    )


def test_two_defaults_for_one_field(elf_tree: ElfTree) -> None:
    _fails(
        elf_tree,
        "gotpcrel32s",
        '"got(symbol) + addend - place"',
        '"symbol + addend - place"',
        "also the relocation of a 32-bit field of isa/EA/PCDISP",
    )


def test_notation_of_another_name(elf_tree: ElfTree) -> None:
    _fails(elf_tree, "abs64", "notation: abs64", "notation: abs32s", "notation of R_BEDROCK_ABS64 is abs64")


def test_value_called_as_a_function(elf_tree: ElfTree) -> None:
    _fails(
        elf_tree,
        "image_rel64",
        '"symbol + addend - image_base"',
        '"image_base(symbol)"',
        "image_base is not a function",
    )


def test_six_bit_field_in_an_instruction(elf_tree: ElfTree) -> None:
    _fails(
        elf_tree,
        "sub6",
        "  - data",
        "  - {operand: immediate}",
        "immediate operand of any instruction has no 6-bit field",
    )


def test_uleb128_field_in_an_instruction(elf_tree: ElfTree) -> None:
    _fails(elf_tree, "set_uleb128", "  - data", "  - {form: isa/EA/IMM}", "isa/EA/IMM payload has no ULEB128 field")


def test_place_of_another_relocation_with_a_field(elf_tree: ElfTree) -> None:
    _fails(
        elf_tree, "abs32s", "  - data", "  - relocation", "place of the relocation that it marks has no 32-bit field"
    )
