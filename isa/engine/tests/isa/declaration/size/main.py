import pytest
from pydantic import ValidationError

from bedrock.declaration.main import load
from bedrock.isa.declaration.size.main import SizeDeclaration
from tests.specification import ISA


def test_sizes_read() -> None:
    size = load(SizeDeclaration, ISA / "size.yaml")
    assert [(entry.name, entry.bytes) for entry in size.sizes] == [("B", 1), ("W", 2), ("L", 4), ("Q", 8)]
    assert size.sets["SIZE_LQ"] == {"L": 0, "Q": 1}


def test_rejects_a_floating_point_format() -> None:
    with pytest.raises(ValidationError):
        SizeDeclaration.model_validate({"sizes": [{"name": "S", "title": "Single", "bytes": 4, "format": "binary32"}]})


def test_rejects_the_vector_bytes_branch() -> None:
    with pytest.raises(ValidationError):
        SizeDeclaration.model_validate(
            {"sizes": [{"name": "V", "title": "t", "bytes": {"field": "isa/cpuid#V", "unit": "isa/size#Q"}}]}
        )
