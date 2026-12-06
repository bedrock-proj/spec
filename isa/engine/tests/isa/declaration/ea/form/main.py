from pathlib import Path

import pytest
from pydantic import TypeAdapter, ValidationError

from bedrock.isa.declaration.ea.form.escape import EaEscapeFormDeclaration
from bedrock.isa.declaration.ea.form.field.register import EaFormRegisterBitLayoutFieldDeclaration
from bedrock.isa.declaration.ea.form.field.size import EaFormSizeBitLayoutFieldDeclaration
from bedrock.isa.declaration.ea.form.immediate import EaImmediateFormDeclaration
from bedrock.isa.declaration.ea.form.main import EaFormDeclaration
from bedrock.isa.declaration.ea.form.memory import EaMemoryFormDeclaration
from tests.specification import ISA, item_files, read_yaml

FORM = TypeAdapter[EaFormDeclaration](EaFormDeclaration)


FILES = item_files((ISA / "ea").glob("*/*/form.yaml"))


def test_forms_of_the_base_profile() -> None:
    assert len(FILES) == 26


# VECTOR adds no form kind, so the base type reads its profile too.
VECTOR_FILES = item_files((ISA / "extensions/VECTOR/ea").glob("*/*/form.yaml"))


def test_forms_of_the_vector_profile() -> None:
    assert len(VECTOR_FILES) == 22


@pytest.mark.parametrize("path", VECTOR_FILES, ids=lambda path: path.parent.name)
def test_every_vector_form_reads(path: Path) -> None:
    FORM.validate_python(read_yaml(path))


@pytest.mark.parametrize("path", FILES, ids=lambda path: path.parent.name)
def test_every_form_reads(path: Path) -> None:
    FORM.validate_python(read_yaml(path))


def test_memory_form_reads_its_address() -> None:
    form = FORM.validate_python(read_yaml(ISA / "ea/EA/SPIDXPOSTINC/form.yaml"))
    assert isinstance(form, EaMemoryFormDeclaration)
    assert form.address.base is not None and not hasattr(form.address.base, "field")
    assert form.address.index is not None and (form.address.index.field, form.address.index.update) == ("i", "post_inc")
    assert isinstance(form.fields[0], EaFormRegisterBitLayoutFieldDeclaration)


def test_absolute_form_has_an_empty_address() -> None:
    form = FORM.validate_python(read_yaml(ISA / "ea/EA/ABS/form.yaml"))
    assert isinstance(form, EaMemoryFormDeclaration) and form.role == "absolute"
    assert (form.address.base, form.address.index, form.address.segment) == (None, None, None)
    size = form.fields[0]
    assert (
        isinstance(size, EaFormSizeBitLayoutFieldDeclaration)
        and size.allowed is not None
        and size.allowed.values == {"L", "Q"}
    )


def test_escape_form_has_descriptor_bytes() -> None:
    form = FORM.validate_python(read_yaml(ISA / "ea/EA/EXT/form.yaml"))
    assert isinstance(form, EaEscapeFormDeclaration)
    assert [variant.descriptor_bytes for variant in form.variants] == [1, 1, 2, 2]


def test_immediate_form_reads() -> None:
    assert isinstance(FORM.validate_python(read_yaml(ISA / "ea/EA/IMM/form.yaml")), EaImmediateFormDeclaration)


def test_rejects_an_extension_kind() -> None:
    with pytest.raises(ValidationError):
        FORM.validate_python({"title": "t", "kind": "float_immediate", "description": "d", "variants": []})


def test_memory_form_needs_an_address() -> None:
    with pytest.raises(ValidationError):
        FORM.validate_python({"title": "t", "kind": "memory", "description": "d", "variants": [{"encoding": "0"}]})
