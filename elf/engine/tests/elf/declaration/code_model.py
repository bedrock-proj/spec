from pathlib import Path

import pytest
from pydantic import ValidationError

from bedrock.declaration.main import load
from bedrock.elf.declaration.code_model import CodeModelDeclaration
from tests.specification import ELF, item_files

FILES = item_files((ELF / "code_models").glob("*/code_model.yaml"))


def test_code_models() -> None:
    assert [path.parent.name for path in FILES] == ["high", "large", "low", "medium", "small"]


@pytest.mark.parametrize("path", FILES, ids=lambda path: path.parent.name)
def test_every_code_model_reads(path: Path) -> None:
    assert load(CodeModelDeclaration, path.parent).relocations


def test_rejects_a_relocation_name() -> None:
    with pytest.raises(ValidationError):
        CodeModelDeclaration.model_validate({"relocations": ["R_BEDROCK_CALL32S"]})
