import pytest
from pydantic import ValidationError

from bedrock.declaration.main import load
from bedrock.elf.declaration.header import ElfHeaderDeclaration, ElfHeaderIdentificationDeclaration
from tests.specification import ELF


def test_header_reads() -> None:
    header = load(ElfHeaderDeclaration, ELF / "header.yaml")
    assert (header.machine.name, header.machine.value, header.flags) == ("EM_BEDROCK", 0xFFB0, 0)
    assert header.identification.EI_OSABI == ["ELFOSABI_NONE", "ELFOSABI_GNU"]


def test_rejects_a_single_osabi() -> None:
    with pytest.raises(ValidationError):
        ElfHeaderIdentificationDeclaration.model_validate(
            {"EI_CLASS": "ELFCLASS64", "EI_DATA": "ELFDATA2LSB", "EI_OSABI": "ELFOSABI_NONE"}
        )
