import pytest
from pydantic import ValidationError

from bedrock.declaration.layout.main import GenericBitLayoutPatternDeclaration
from bedrock.declaration.main import load
from bedrock.isa.declaration.page_table.descriptor import PageTableDescriptorSelectorDeclaration
from bedrock.isa.declaration.page_table.main import PageTableDeclaration
from tests.specification import ISA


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
