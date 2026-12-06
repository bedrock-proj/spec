from pathlib import Path

import pytest
from pydantic import ValidationError

from bedrock.declaration.main import load
from bedrock.fp.declaration.ea.form.main import EaFormDeclaration
from tests.specification import ISA, item_files

FP = ISA / "extensions/FP"


FILES = item_files((FP / "ea").glob("*/*/form.yaml"))


def test_forms_of_the_floating_point_profile() -> None:
    assert len(FILES) == 25


@pytest.mark.parametrize("path", FILES, ids=lambda path: path.parent.name)
def test_every_form_reads(path: Path) -> None:
    load(EaFormDeclaration, path)


def test_immediate_form_is_floating_point() -> None:
    form = load(EaFormDeclaration, FP / "ea/FEA/IMM/form.yaml")
    assert form.kind == "float_immediate"
    assert form.fields[0].name == "size"


def test_rejects_an_unknown_kind() -> None:
    with pytest.raises(ValidationError):
        EaFormDeclaration.model_validate({"title": "t", "kind": "vector_immediate", "description": "d", "variants": []})
