from pathlib import Path

import pytest
from pydantic import ValidationError

from bedrock.declaration.main import load
from bedrock.isa.declaration.extension import ExtensionDeclaration
from tests.specification import ISA, item_files

FILES = item_files((ISA / "extensions").glob("*/extension.yaml"))


def test_extensions() -> None:
    assert sorted(path.parent.name for path in FILES) == ["CFI", "FP", "FPTRANSA", "VECTOR", "VECTORFP", "WAIT"]


@pytest.mark.parametrize("path", FILES, ids=lambda path: path.parent.name)
def test_every_extension_reads(path: Path) -> None:
    load(ExtensionDeclaration, path)


def test_depends_is_optional() -> None:
    assert load(ExtensionDeclaration, ISA / "extensions/FP/extension.yaml").depends == ()
    depends = load(ExtensionDeclaration, ISA / "extensions/VECTORFP/extension.yaml").depends
    assert [reference.path for reference in depends] == [("extensions", "FP"), ("extensions", "VECTOR")]


def test_rejects_a_name_in_place_of_a_reference_list() -> None:
    with pytest.raises(ValidationError):
        ExtensionDeclaration.model_validate({"description": "d", "depends": "isa/extensions/FP"})
