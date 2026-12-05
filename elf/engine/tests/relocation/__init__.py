"""The relocation collection: its declarations, the places that each names and the default relocations (U-147, U-149,
elf-abi/relocations).
"""

from __future__ import annotations

from collections.abc import Callable

import pytest

from bedrock.declaration.error import LoadError
from bedrock.declaration.path import Path
from bedrock.elf.relocation import default_relocations
from bedrock.elf.specification import ElfAbi


def test_table_of_the_source(elf: ElfAbi) -> None:
    relocations = list(elf.relocations)
    assert [relocation.number for relocation in relocations] == list(range(69))
    found = {relocation.name: relocation for relocation in relocations}
    pcrel = found["R_BEDROCK_PCREL32S"]
    assert (pcrel.number, pcrel.bits, pcrel.signed, pcrel.notation) == (15, 32, True, "pcrel32s")
    assert found["R_BEDROCK_TLSDESC"].bits == 128
    assert found["R_BEDROCK_JUMP_SLOT"].notation is None
    assert (found["R_BEDROCK_SUB6"].number, found["R_BEDROCK_SUB6"].bits) == (62, 6)
    assert (found["R_BEDROCK_SUB_ULEB128"].number, found["R_BEDROCK_SUB_ULEB128"].bits) == (68, "uleb128")


def _defaults(elf: ElfAbi) -> dict[tuple[Path | None, int | str, bool], str]:
    found = default_relocations(elf.relocations, elf.isa)
    return {key: relocation.name for key, relocation in found.items()}


def test_default_of_a_32_bit_call_and_branch(elf: ElfAbi) -> None:
    # Relocations chapter: CALL func with a 32-bit target payload selects R_BEDROCK_CALL32S.
    defaults = _defaults(elf)
    assert defaults[Path.parse("isa/instructions/CALL"), 32, True] == "R_BEDROCK_CALL32S"
    assert defaults[Path.parse("isa/instructions/JMP"), 32, True] == "R_BEDROCK_BRDISP32S"
    assert defaults[Path.parse("isa/EA/PCDISP"), 32, True] == "R_BEDROCK_PCREL32S"


def test_default_of_a_32_bit_data_word(elf: ElfAbi) -> None:
    assert _defaults(elf)[None, 32, False] == "R_BEDROCK_ABS32S"


def test_default_follows_whether_the_instruction_adds_the_field_to_its_address(
    changed: Callable[..., ElfAbi],
) -> None:
    # An absolute and a relative relocation of 32 bits with each other's places.
    loaded = changed(
        (
            "elf/relocations/imm32s/relocation.yaml",
            "  - {form: isa/EA/IMM}\n",
            "  - {form: isa/EA/IMM}\n  - {operand: relative_target}\n  - {form: isa/EA/PCDISP}\n",
        ),
        ("elf/relocations/pcrel32s/relocation.yaml", "  - data\n", "  - data\n  - {operand: immediate}\n"),
    )
    defaults = _defaults(loaded)
    assert defaults[Path.parse("isa/instructions/ADD"), 32, False] == "R_BEDROCK_IMM32S"
    assert defaults[Path.parse("isa/instructions/CALL"), 32, True] == "R_BEDROCK_CALL32S"
    assert defaults[Path.parse("isa/EA/PCDISP"), 32, True] == "R_BEDROCK_PCREL32S"


def _fails(changed: Callable[..., ElfAbi], relocation: str, old: str, new: str, match: str) -> None:
    with pytest.raises(LoadError, match=match):
        changed((f"elf/relocations/{relocation}/relocation.yaml", old, new))


def test_number_twice(changed: Callable[..., ElfAbi]) -> None:
    _fails(changed, "pcrel16s", "number: 14", "number: 15", "key 15 overlaps 15")


def test_notation_of_another_name(changed: Callable[..., ElfAbi]) -> None:
    _fails(changed, "abs64", "notation: abs64", "notation: abs32s", "notation of R_BEDROCK_ABS64 is abs64")


def test_name_without_the_prefix(changed: Callable[..., ElfAbi]) -> None:
    _fails(changed, "add8", "name: R_BEDROCK_ADD8", "name: BEDROCK_ADD8", "a relocation name starts with R_BEDROCK_")


def test_notation_follows_the_declared_prefix(changed: Callable[..., ElfAbi]) -> None:
    # The notation of R_BEDROCK_ABS8 is abs8 only while the declared prefix is R_BEDROCK_.
    with pytest.raises(LoadError, match="notation of R_BEDROCK_ABS8 is bedrock_abs8"):
        changed(("elf/relocations/naming.yaml", "prefix: R_BEDROCK_", "prefix: R_"))


def test_operand_kind_that_no_operand_has(changed: Callable[..., ElfAbi]) -> None:
    _fails(changed, "imm32s", "{operand: immediate}", "{operand: immediates}", "immediates operand of any instruction")


def test_form_without_the_width(changed: Callable[..., ElfAbi]) -> None:
    # elf-abi/relocations: ABS has no 8-bit payload.
    _fails(changed, "disp8s", "  - {form: isa/EA/EXT}", "  - {form: isa/EA/ABS}", "isa/EA/ABS payload has no 8-bit")


def test_instruction_without_the_width(changed: Callable[..., ElfAbi]) -> None:
    _fails(
        changed,
        "brdisp32s",
        "      - isa/instructions/Jcc\n",
        "      - isa/instructions/Jcc\n      - isa/instructions/CMPJcc\n",
        "isa/instructions/CMPJcc has no 32-bit field",
    )


def test_six_bit_field_in_an_instruction(changed: Callable[..., ElfAbi]) -> None:
    _fails(changed, "sub6", "  - data", "  - {operand: immediate}", "immediate operand of any instruction has no 6-bit")


def test_uleb128_field_in_a_payload(changed: Callable[..., ElfAbi]) -> None:
    _fails(changed, "set_uleb128", "  - data", "  - {form: isa/EA/IMM}", "isa/EA/IMM payload has no uleb128 field")


def test_place_of_another_relocation_with_a_field(changed: Callable[..., ElfAbi]) -> None:
    _fails(changed, "abs32s", "  - data", "  - relocation", "relocation that it marks has no 32-bit field")


def test_two_defaults_for_one_field(changed: Callable[..., ElfAbi]) -> None:
    _fails(
        changed,
        "gotpcrel32s",
        '"got(symbol) + addend - place"',
        '"symbol + addend - place"',
        "also the relocation of a 32-bit field of isa/EA/PCDISP",
    )


def test_no_default_for_a_label_assignment(changed: Callable[..., ElfAbi]) -> None:
    _fails(changed, "set32", "places:", "notation: set32\nplaces:", "also the relocation of a 32-bit field of a data")


def test_overflow_rule_without_a_field(changed: Callable[..., ElfAbi]) -> None:
    _fails(changed, "copy", "bits: variable", "bits: variable\noverflow: wrap", "has no overflow rule")
