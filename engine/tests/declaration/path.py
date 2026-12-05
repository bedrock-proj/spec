import pytest
from pydantic import BaseModel

from bedrock.declaration.path import Path


class Holder(BaseModel):
    target: Path


@pytest.mark.parametrize(
    ("text", "declaration_parts", "inner_names"),
    [
        pytest.param("isa", ("isa",), (), id="specification root"),
        pytest.param("isa/registers/GENERAL/R0", ("isa", "registers", "GENERAL", "R0"), (), id="collection element"),
        pytest.param("c/abi/types", ("c", "abi", "types"), (), id="file declaration"),
        pytest.param("isa/memory_order#ACQUIRE", ("isa", "memory_order"), ("ACQUIRE",), id="name in a declaration"),
        pytest.param("isa/page_table#LEAF.AM.RX", ("isa", "page_table"), ("LEAF", "AM", "RX"), id="nested names"),
    ],
)
def test_declaration_field_reads_a_path(
    text: str, declaration_parts: tuple[str, ...], inner_names: tuple[str, ...]
) -> None:
    target = Holder.model_validate({"target": text}).target
    assert (target.declaration_parts, target.inner_names) == (declaration_parts, inner_names)
    assert str(target) == text


@pytest.mark.parametrize(
    "raw",
    [
        pytest.param("isa//R0", id="empty part"),
        pytest.param("isa/registers/", id="trailing slash"),
        pytest.param("isa/memory_order#", id="no name after #"),
        pytest.param("isa/page_table#LEAF..P", id="empty name"),
        pytest.param("isa/registers/GENERAL/R{n}", id="array template"),
        pytest.param("isa/size#Q#R", id="two #"),
        pytest.param("#ACQUIRE", id="no declaration"),
        pytest.param(7, id="not a string"),
    ],
)
def test_malformed_path_is_rejected(raw: object) -> None:
    with pytest.raises(ValueError):
        Holder.model_validate({"target": raw})
