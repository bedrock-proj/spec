import pytest
from pydantic import ValidationError

from bedrock.declaration.main import load
from bedrock.elf.declaration.section_flags import SectionFlagsDeclaration
from tests.specification import ELF


def test_section_flags_read() -> None:
    flags = load(SectionFlagsDeclaration, ELF / "section_flags.yaml").flags
    assert [(flag.name, flag.value) for flag in flags] == [("SHF_BEDROCK_PURECODE", 0x20000000)]


def test_rejects_a_flag_without_value() -> None:
    with pytest.raises(ValidationError):
        SectionFlagsDeclaration.model_validate({"flags": [{"name": "SHF_BEDROCK_PURECODE", "description": "d"}]})
