import pytest
from pydantic import ValidationError

from bedrock.declaration.main import load
from bedrock.fp.declaration.size.main import SizeDeclaration
from tests.specification import ISA

FP = ISA / "extensions/FP"


def test_floating_point_sizes_read() -> None:
    size = load(SizeDeclaration, FP / "size.yaml")
    assert [(entry.name, entry.format) for entry in size.sizes] == [
        ("H", "binary16"),
        ("S", "binary32"),
        ("D", "binary64"),
    ]
    assert size.sets["SIZE_HSD"] == {"H": 1, "S": 2, "D": 3}


def test_rejects_a_size_without_format() -> None:
    with pytest.raises(ValidationError):
        SizeDeclaration.model_validate({"sizes": [{"name": "S", "title": "Single", "bytes": 4}]})
