"""Program properties (elf-abi/object-format)."""

from __future__ import annotations

from collections.abc import Callable

import pytest

from bedrock.declaration.error import LoadError
from bedrock.declaration.path import Path
from bedrock.elf.properties import ProgramProperties
from bedrock.elf.specification import ElfAbi

FILE = "elf/properties.yaml"


def test_bits_are_numbered_in_declaration_order(elf: ElfAbi) -> None:
    properties = elf.require(Path.parse("elf/PROPERTIES"), ProgramProperties)
    numbered = {
        bit_set.name: [(item.number, item.bit.name) for item in bit_set.numbered()] for bit_set in properties.bit_sets
    }
    assert numbered["feature bits"] == [(0, "GNU_PROPERTY_BEDROCK_FEATURE_1_CFI")]
    assert numbered["instruction set bits"][5] == (5, "GNU_PROPERTY_BEDROCK_ISA_1_CFI")


def test_properties_in_type_order(elf: ElfAbi) -> None:
    properties = elf.require(Path.parse("elf/PROPERTIES"), ProgramProperties)
    assert [prop.type for prop in properties.by_type()] == [0xC000_0000, 0xC000_0001, 0xC000_0002, 0xC000_0003]


@pytest.mark.parametrize("value", ["0xbfffffff", "0xe0000000"])
def test_type_outside_the_processor_range(value: str, changed: Callable[..., ElfAbi]) -> None:
    with pytest.raises(LoadError, match="outside GNU_PROPERTY_LOPROC"):
        changed((FILE, "type: 0xc0000002", f"type: {value}"))


def test_two_properties_with_one_type(changed: Callable[..., ElfAbi]) -> None:
    with pytest.raises(LoadError, match="share the type 0xc0000000"):
        changed((FILE, "type: 0xc0000002", "type: 0xc0000000"))


def test_property_of_values_merges_only_by_equal(changed: Callable[..., ElfAbi]) -> None:
    with pytest.raises(LoadError, match="a property of values merges by equal"):
        changed((FILE, "type: 0xc0000003, merge: equal", "type: 0xc0000003, merge: and"))


def test_property_of_bits_does_not_merge_by_equal(changed: Callable[..., ElfAbi]) -> None:
    with pytest.raises(LoadError, match="a property of bits merges by and, or or or_and"):
        changed((FILE, "type: 0xc0000000, merge: and", "type: 0xc0000000, merge: equal"))


def test_two_values_with_one_value(changed: Callable[..., ElfAbi]) -> None:
    with pytest.raises(LoadError, match="share the value 0"):
        changed((FILE, "CONTINUATION_PROTECTED, value: 1", "CONTINUATION_PROTECTED, value: 0"))


def test_bit_names_a_missing_extension(changed: Callable[..., ElfAbi]) -> None:
    with pytest.raises(LoadError, match="unresolved reference isa/extensions/AWAIT"):
        changed((FILE, "extension: isa/extensions/WAIT}", "extension: isa/extensions/AWAIT}"))


def test_bit_names_the_base(changed: Callable[..., ElfAbi]) -> None:
    with pytest.raises(LoadError, match="isa is not an extension"):
        changed((FILE, "extension: isa/extensions/WAIT}", "extension: isa}"))


def test_two_bits_with_one_name(changed: Callable[..., ElfAbi]) -> None:
    with pytest.raises(LoadError, match="GNU_PROPERTY_BEDROCK_ISA_1_FP has two entries"):
        changed((FILE, "{name: GNU_PROPERTY_BEDROCK_ISA_1_WAIT,", "{name: GNU_PROPERTY_BEDROCK_ISA_1_FP,"))


def test_two_bits_with_one_extension(changed: Callable[..., ElfAbi]) -> None:
    with pytest.raises(LoadError, match="isa/extensions/FP has two bits"):
        changed((FILE, "extension: isa/extensions/WAIT}", "extension: isa/extensions/FP}"))


def test_bits_miss_an_extension(changed: Callable[..., ElfAbi]) -> None:
    with pytest.raises(LoadError, match="isa/extensions/WAIT has no bit"):
        changed((FILE, "      - {name: GNU_PROPERTY_BEDROCK_ISA_1_WAIT, extension: isa/extensions/WAIT}\n", ""))
