from pathlib import Path

import pytest
from pydantic import ValidationError

from bedrock.declaration.main import load
from bedrock.isa.declaration.event.error_code import ProcessorEventErrorCodeDeclaration
from tests.specification import ISA, item_files, read_mapping

FILES = item_files(ISA.rglob("error_code.yaml"))


def test_error_codes_of_every_module() -> None:
    assert len(FILES) == 7


@pytest.mark.parametrize("path", FILES, ids=lambda path: str(path.relative_to(ISA)))
def test_every_error_code_reads(path: Path) -> None:
    load(ProcessorEventErrorCodeDeclaration, path.parent)


def test_rejects_a_missing_layout() -> None:
    data = read_mapping(ISA / "event/error_codes/PAGE/error_code.yaml")
    del data["layout"]
    with pytest.raises(ValidationError):
        ProcessorEventErrorCodeDeclaration.model_validate(data)
