from typing import cast

import pytest
from pydantic import ValidationError

from bedrock.declaration.layout.main import GenericBitLayoutPatternDeclaration
from bedrock.declaration.main import load, validate
from bedrock.declaration.reference_text import SpecificationReferenceText
from bedrock.isa.declaration.page_table.main import PageTableDeclaration, PageTableFormatDeclaration
from tests.specification import ISA, at, read_mapping, replaced


def test_page_table_reads() -> None:
    table = load(PageTableDeclaration, ISA / "page_table.yaml")
    assert table.root.members == ("ROOT_PAGE",)
    assert [(format_.name, format_.root_level) for format_ in table.formats] == [("LA45", "L3"), ("LA56", "L4")]
    assert sorted(table.descriptors) == ["LEAF", "TABLE"]


def test_index_fields_are_the_levels_in_pattern_order() -> None:
    layout = load(PageTableDeclaration, ISA / "page_table.yaml").linear_address
    assert isinstance(layout, GenericBitLayoutPatternDeclaration)
    fields = layout.fields
    assert [field.name for field in fields if field.kind == "index"] == ["L4", "L3", "L2", "L1"]
    assert (fields[0].kind, fields[-1].kind) == ("sign", "offset")


def test_rejects_a_per_format_layout() -> None:
    with pytest.raises(ValidationError):
        PageTableFormatDeclaration.model_validate(
            {
                "name": "LA45",
                "selector": SpecificationReferenceText("isa/control_registers/PTCR#TT.LA45"),
                "root_level": "L3",
                "va_layout": {},
            }
        )


def test_linear_address_layout_is_checked() -> None:
    data = read_mapping(ISA / "page_table.yaml")
    pattern = cast(str, at(data, ("linear_address", "pattern")))
    with pytest.raises(ValidationError, match=r"pattern letters with no field: \['z'\]"):
        validate(PageTableDeclaration, replaced(data, ("linear_address", "pattern"), pattern + "z"))


def test_rejects_a_root_level_that_is_not_an_index_field() -> None:
    data = read_mapping(ISA / "page_table.yaml")
    with pytest.raises(ValidationError, match="root level 'OFFSET'"):
        validate(PageTableDeclaration, replaced(data, ("formats", 0, "root_level"), "OFFSET"))


def test_a_reference_linear_address_skips_the_root_level_check() -> None:
    data = replaced(
        read_mapping(ISA / "page_table.yaml"), ("linear_address",), SpecificationReferenceText("isa/registers/X")
    )
    validate(PageTableDeclaration, replaced(data, ("formats", 0, "root_level"), "OFFSET"))
