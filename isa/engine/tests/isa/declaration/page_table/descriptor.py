import pytest
from pydantic import ValidationError

from bedrock.declaration.layout.main import GenericBitLayoutPatternDeclaration
from bedrock.declaration.main import load, validate
from bedrock.declaration.reference_text import SpecificationReferenceText
from bedrock.isa.declaration.page_table.descriptor import PageTableDescriptorSelectorDeclaration
from bedrock.isa.declaration.page_table.main import PageTableDeclaration
from tests.specification import ISA, read_mapping, replaced


def test_descriptors_read() -> None:
    descriptors = load(PageTableDeclaration, ISA / "page_table.yaml").descriptors
    leaf, table = descriptors["LEAF"], descriptors["TABLE"]
    assert (leaf.selector.field, leaf.selector.value, leaf.frame, leaf.next_table) == ("T", 0, "PFN", None)
    assert (table.selector.value, table.frame, table.next_table) == (1, None, "NEXT_TABLE")
    assert isinstance(leaf.layout, GenericBitLayoutPatternDeclaration)
    assert [field.name for field in leaf.layout.fields if field.values] == ["CP", "AM"]


def test_selector_field_is_a_letter() -> None:
    with pytest.raises(ValidationError):
        PageTableDescriptorSelectorDeclaration.model_validate({"field": "TT", "value": 0})


@pytest.mark.parametrize(
    ("path", "value", "message"),
    [
        (("descriptors", "LEAF", "selector", "field"), "X", "selector field 'X'"),
        (("descriptors", "LEAF", "frame"), "NOPE", "frame 'NOPE'"),
        (("descriptors", "TABLE", "next_table"), "NOPE", "next_table 'NOPE'"),
    ],
    ids=["selector", "frame", "next table"],
)
def test_rejects_a_name_that_is_not_in_the_layout(path: tuple[str, ...], value: str, message: str) -> None:
    data = read_mapping(ISA / "page_table.yaml")
    with pytest.raises(ValidationError, match=message):
        validate(PageTableDeclaration, replaced(data, path, value))


def test_a_reference_layout_skips_the_name_checks() -> None:
    data = replaced(
        read_mapping(ISA / "page_table.yaml"),
        ("descriptors", "LEAF", "layout"),
        SpecificationReferenceText("isa/registers/X"),
    )
    validate(PageTableDeclaration, replaced(data, ("descriptors", "LEAF", "frame"), "NOPE"))
