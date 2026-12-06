from pathlib import Path

import pytest

from bedrock.declaration.layout.main import GenericBitLayoutPatternDeclaration
from bedrock.declaration.main import load
from bedrock.isa.declaration.register.format import RegisterFormatDeclaration
from tests.specification import ISA, item_files

FILES = item_files(ISA.rglob("format.yaml"))


def test_formats_of_every_module() -> None:
    assert len(FILES) == 2


@pytest.mark.parametrize("path", FILES, ids=lambda path: str(path.relative_to(ISA)))
def test_every_format_reads(path: Path) -> None:
    load(RegisterFormatDeclaration, path)


def test_segment_layout() -> None:
    layout = load(RegisterFormatDeclaration, ISA / "registers/formats/SEGMENT/format.yaml").layout
    assert isinstance(layout, GenericBitLayoutPatternDeclaration) and len(layout.fields) == 4
