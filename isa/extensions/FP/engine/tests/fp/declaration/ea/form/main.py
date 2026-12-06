from pathlib import Path

import pytest
from pydantic import TypeAdapter, ValidationError

from bedrock.fp.declaration.ea.form.float_immediate import EaFloatImmediateFormDeclaration
from bedrock.fp.declaration.ea.form.main import EaFormDeclaration
from tests.specification import ISA, item_files, read_yaml

FP = ISA / "extensions/FP"
FORM = TypeAdapter[EaFormDeclaration](EaFormDeclaration)


FILES = item_files((FP / "ea").glob("*/*/form.yaml"))


def test_forms_of_the_floating_point_profile() -> None:
    assert len(FILES) == 25


@pytest.mark.parametrize("path", FILES, ids=lambda path: path.parent.name)
def test_every_form_reads(path: Path) -> None:
    FORM.validate_python(read_yaml(path))


def test_immediate_form_is_floating_point() -> None:
    form = FORM.validate_python(read_yaml(FP / "ea/FEA/IMM/form.yaml"))
    assert isinstance(form, EaFloatImmediateFormDeclaration)
    assert form.fields[0].name == "size"


def test_rejects_an_unknown_kind() -> None:
    with pytest.raises(ValidationError):
        FORM.validate_python({"title": "t", "kind": "vector_immediate", "description": "d", "variants": []})
