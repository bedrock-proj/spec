from pathlib import Path

import pytest
from pydantic import ValidationError

from bedrock.declaration.main import load
from bedrock.declaration.reference import SpecificationReferenceDeclaration
from bedrock.isa.declaration.ea.form.main import EaFormDeclaration
from tests.specification import ISA, item_files

FILES = item_files((ISA / "ea").glob("*/*/form.yaml"))


def test_forms_of_the_base_profile() -> None:
    assert len(FILES) == 26


# VECTOR adds no EA form words, so the base type reads its profile too.
VECTOR_FILES = item_files((ISA / "extensions/VECTOR/ea").glob("*/*/form.yaml"))


def test_forms_of_the_vector_profile() -> None:
    assert len(VECTOR_FILES) == 22


@pytest.mark.parametrize("path", [*FILES, *VECTOR_FILES], ids=lambda path: str(path.parent.relative_to(ISA)))
def test_every_form_reads(path: Path) -> None:
    load(EaFormDeclaration, path)


def _load(name: str) -> EaFormDeclaration:
    return load(EaFormDeclaration, ISA / f"ea/EA/{name}/form.yaml")


def test_address_terms_are_one_record() -> None:
    form = _load("SPIDXPOSTINC")
    assert form.kind == "memory" and form.address is not None
    base, index = form.address.base, form.address.index
    assert base is not None and isinstance(base.register_, SpecificationReferenceDeclaration) and base.field is None
    assert index is not None and (index.field, index.update) == ("i", "post_inc")
    assert form.fields[0].group is not None


def test_absolute_form_has_an_empty_address() -> None:
    form = _load("ABS")
    assert form.role == "absolute" and form.address is not None
    assert (form.address.base, form.address.index, form.address.segment) == (None, None, None)
    size = form.fields[0]
    assert (size.kind, set(size.allowed)) == ("size", {"L", "Q"})


def test_escape_form_has_descriptor_bytes() -> None:
    form = _load("EXT")
    assert form.kind == "escape"
    assert [variant.descriptor_bytes for variant in form.variants] == [1, 1, 2, 2]


def test_immediate_form_reads() -> None:
    assert _load("IMM").kind == "immediate"


def test_rejects_an_fp_word() -> None:
    with pytest.raises(ValidationError):
        EaFormDeclaration.model_validate({"title": "t", "kind": "float_immediate", "description": "d", "variants": []})
