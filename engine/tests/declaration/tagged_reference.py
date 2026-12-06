from pathlib import Path

import pytest
from pydantic import TypeAdapter, ValidationError
from ruamel.yaml.constructor import ConstructorError

from bedrock.declaration.latex_string import LatexString
from bedrock.declaration.main import read_yaml
from bedrock.declaration.tagged_reference import TaggedSpecificationReference


def _read(tmp_path: Path, text: str) -> object:
    path = tmp_path / "file.yaml"
    path.write_text(text)
    return read_yaml(path)


def test_reads_a_tagged_scalar_in_a_block_and_in_a_flow_list(tmp_path: Path) -> None:
    data = _read(tmp_path, "a: !ref isa/size#Q\nb: [!ref isa/ea/EA/IMM, !ref 'c/abi/types']\n")
    assert data == {
        "a": TaggedSpecificationReference("isa/size#Q"),
        "b": [TaggedSpecificationReference("isa/ea/EA/IMM"), TaggedSpecificationReference("c/abi/types")],
    }


@pytest.mark.parametrize("text", ["a: !ref {x: 1}\n", "a: !ref [isa/size]\n"])
def test_a_tag_on_a_mapping_or_list_is_an_error(tmp_path: Path, text: str) -> None:
    with pytest.raises(ConstructorError, match="`!ref` tags a string"):
        _read(tmp_path, text)


def test_a_tagged_value_is_not_text() -> None:
    with pytest.raises(ValidationError):
        TypeAdapter[LatexString](LatexString).validate_python(TaggedSpecificationReference("isa/size"))
