from pathlib import Path

import pytest
from pydantic import ValidationError

from bedrock.declaration.main import load, validate
from bedrock.declaration.reference import SpecificationReferenceDeclaration
from bedrock.isa.declaration.ea.form.main import EaFormDeclaration
from tests.specification import ISA, item_files, read_mapping, replaced

FILES = item_files((ISA / "ea").glob("*/*/form.yaml"))


def test_forms_of_the_base_profile() -> None:
    assert len(FILES) == 27


# VECTOR adds no EA form words, so the base type reads its profile too.
VECTOR_FILES = item_files((ISA / "extensions/VECTOR/ea").glob("*/*/form.yaml"))


def test_forms_of_the_vector_profile() -> None:
    assert len(VECTOR_FILES) == 23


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


def test_escape_forms_have_descriptor_bytes() -> None:
    plain, displaced = _load("EXT"), _load("EXTDISP")
    assert (plain.kind, displaced.kind) == ("escape", "escape")
    assert [v.descriptor_bytes for v in plain.variants] == [1, 2]
    assert [v.descriptor_bytes for v in displaced.variants] == [1, 2]
    assert plain.fields == () and [f.letter for f in displaced.fields] == ["d"]


def test_immediate_form_reads() -> None:
    assert _load("IMM").kind == "immediate"


def test_rejects_an_fp_word() -> None:
    with pytest.raises(ValidationError):
        EaFormDeclaration.model_validate({"title": "t", "kind": "float_immediate", "description": "d", "variants": []})


def _gprdisp() -> dict[str, object]:
    return read_mapping(ISA / "ea/EA/GPRDISP/form.yaml")


def test_rejects_a_variant_without_a_field_letter() -> None:
    with pytest.raises(ValidationError, match=r"variant 0 .*letters not in the encoding: \['d'\]"):
        validate(EaFormDeclaration, replaced(_gprdisp(), ("variants", 0, "encoding"), "1rrrr00"))


def test_rejects_a_variant_letter_without_a_field() -> None:
    with pytest.raises(ValidationError, match=r"variant 0 .*encoding letters with no field: \['x'\]"):
        validate(EaFormDeclaration, replaced(_gprdisp(), ("variants", 0, "encoding"), "1rrrrdx"))


def test_rejects_a_repeated_field_letter() -> None:
    with pytest.raises(ValidationError, match=r"field letters written twice in a form: \['r'\]"):
        validate(EaFormDeclaration, replaced(_gprdisp(), ("fields", 1, "letter"), "r"))


@pytest.mark.parametrize("term", ["base", "index", "segment"])
def test_rejects_an_address_field_that_is_not_a_letter_of_the_form(term: str) -> None:
    data = replaced(_gprdisp(), ("address", term), {"field": "x"})
    with pytest.raises(ValidationError, match=rf"address {term} field 'x' is not a field letter of the form"):
        validate(EaFormDeclaration, data)
