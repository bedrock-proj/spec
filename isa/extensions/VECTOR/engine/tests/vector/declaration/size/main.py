import pytest
from pydantic import ValidationError

from bedrock.declaration.main import load
from bedrock.vector.declaration.size.main import SizeDeclaration
from bedrock.vector.declaration.size.operand import OperandSizeBytesDeclaration
from tests.specification import ISA

VECTOR = ISA / "extensions/VECTOR"


def test_vector_sizes_read() -> None:
    size = load(SizeDeclaration, VECTOR / "size.yaml")
    assert [entry.name for entry in size.sizes] == ["MAX_VLEN", "MAX_PLEN"]
    bytes_ = size.sizes[0].bytes
    assert isinstance(bytes_, OperandSizeBytesDeclaration) and bytes_.unit.members == ("Q",)
    assert size.sets == {}


def test_bytes_take_both_branches() -> None:
    size = SizeDeclaration.model_validate({"sizes": [{"name": "B", "title": "t", "bytes": 1}]})
    assert size.sizes[0].bytes == 1


def test_rejects_the_fp_format() -> None:
    with pytest.raises(ValidationError):
        SizeDeclaration.model_validate({"sizes": [{"name": "S", "title": "t", "bytes": 4, "format": "binary32"}]})
