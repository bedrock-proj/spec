from pathlib import Path

import pytest
from pydantic import ValidationError

from bedrock.declaration.main import load
from bedrock.isa.declaration.register.format import RegisterFormatDeclaration
from tests.specification import ISA, item_files, read_mapping

FILES = item_files(ISA.rglob("format.yaml"))


def test_formats_of_every_module() -> None:
    assert len(FILES) == 2


@pytest.mark.parametrize("path", FILES, ids=lambda path: str(path.relative_to(ISA)))
def test_every_format_reads(path: Path) -> None:
    load(RegisterFormatDeclaration, path)


def test_segment_layout() -> None:
    format_ = load(RegisterFormatDeclaration, ISA / "registers/formats/SEGMENT/format.yaml")
    assert len(format_.layout.fields) == 4


def test_rejects_a_layout_reference() -> None:
    data = read_mapping(ISA / "registers/formats/SEGMENT/format.yaml")
    with pytest.raises(ValidationError):
        RegisterFormatDeclaration.model_validate({**data, "layout": "isa/registers/formats/SEGMENT"})
