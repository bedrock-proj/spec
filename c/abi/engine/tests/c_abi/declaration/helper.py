from pathlib import Path

import pytest
from pydantic import ValidationError

from bedrock.c_abi.declaration.helper import RuntimeHelperDeclaration
from bedrock.declaration.main import load
from tests.specification import C_ABI, item_files

FILES = item_files((C_ABI / "helpers").glob("*/helper.yaml"))


def test_helpers() -> None:
    assert len(FILES) == 50


@pytest.mark.parametrize("path", FILES, ids=lambda path: path.parent.name)
def test_every_helper_reads(path: Path) -> None:
    load(RuntimeHelperDeclaration, path)


def test_helper_reads_its_types() -> None:
    helper = load(RuntimeHelperDeclaration, C_ABI / "helpers/__eqtf2/helper.yaml")
    assert (helper.operator, helper.returns, helper.parameters) == ("equal", "long", ["_Float128", "_Float128"])


def test_rejects_an_unknown_operator() -> None:
    with pytest.raises(ValidationError):
        RuntimeHelperDeclaration.model_validate(
            {"description": "d", "operator": "power", "returns": "long", "parameters": ["long"]}
        )
