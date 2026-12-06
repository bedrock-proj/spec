import pytest
from pydantic import ValidationError

from bedrock.declaration.main import load
from bedrock.vector.declaration.size.main import SizeDeclaration
from tests.specification import ISA

VECTOR = ISA / "extensions/VECTOR"


def test_vector_sizes_read() -> None:
    size = load(SizeDeclaration, VECTOR / "size.yaml")
    assert [entry.name for entry in size.sizes] == ["MAX_VLEN", "MAX_PLEN"]
    assert size.sizes[0].bytes.unit.members == ("Q",)
    assert size.sets == {}


def test_rejects_a_fixed_byte_count() -> None:
    with pytest.raises(ValidationError):
        SizeDeclaration.model_validate({"sizes": [{"name": "MAX_VLEN", "title": "t", "bytes": 16}]})
