import pytest
from pydantic import ValidationError

from bedrock.declaration.main import load, validate
from bedrock.isa.declaration.size.main import SizeDeclaration
from tests.specification import ISA, read_mapping, replaced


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


def test_rejects_a_set_key_that_is_not_a_size() -> None:
    data = read_mapping(ISA / "size.yaml")
    with pytest.raises(ValidationError, match="NOPE"):
        validate(SizeDeclaration, replaced(data, ("sets", "SIZE_BW"), {"B": 0, "NOPE": 0}))
