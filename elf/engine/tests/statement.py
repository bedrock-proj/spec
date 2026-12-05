"""An instruction statement of an ELF ABI declaration, encoded by the ISA assembler (U-162, U-283)."""

from __future__ import annotations

import pytest

from bedrock.assembler import Assembler
from bedrock.declaration.error import LoadError
from bedrock.declaration.path import Path
from bedrock.declaration.reference import Ref
from bedrock.elf.relocation import Relocation
from bedrock.elf.specification import ElfAbi
from bedrock.elf.statement import Statement


def _statement(elf: ElfAbi, assembly: str, relocation: str | None) -> Statement:
    statement = Statement.model_validate({"assembly": assembly, "relocation": relocation})
    if statement.relocation is not None:
        statement.relocation.resolve(elf.require(statement.relocation.path, Relocation))
    return statement


def test_payload_has_the_width_of_the_relocation(elf: ElfAbi) -> None:
    statement = _statement(elf, "CALL function@call32s", "elf/relocations/R_BEDROCK_CALL32S")
    encoded = statement.encode(Assembler(elf.isa), "test")
    assert [payload.bits for payload in encoded.payloads] == [32]
    assert statement.encoded is encoded


def test_marker_relocation_names_no_payload(elf: ElfAbi) -> None:
    statement = _statement(elf, "CALL [R0]", "elf/relocations/R_BEDROCK_TLSDESC_CALL")
    assert statement.encode(Assembler(elf.isa), "test").payloads == ()


def test_symbol_without_a_relocation(elf: ElfAbi) -> None:
    statement = _statement(elf, "CALL function@call32s", None)
    with pytest.raises(LoadError, match="writes function@call32s, but it has no relocation"):
        statement.encode(Assembler(elf.isa), "test")


def test_symbol_without_a_notation(elf: ElfAbi) -> None:
    statement = _statement(elf, "CALL function", "elf/relocations/R_BEDROCK_CALL32S")
    with pytest.raises(LoadError, match="writes no notation, but its relocation R_BEDROCK_CALL32S is @call32s"):
        statement.encode(Assembler(elf.isa), "test")


def test_not_encoded() -> None:
    with pytest.raises(LoadError, match="is not encoded"):
        _ = Statement(assembly="NOP").encoded


def test_reference_path() -> None:
    statement = Statement.model_validate({"assembly": "NOP", "relocation": "elf/relocations/R_BEDROCK_ALIGN"})
    assert statement.relocation == Ref(Path.parse("elf/relocations/R_BEDROCK_ALIGN"))
