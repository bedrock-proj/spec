import pytest
from pydantic import BaseModel

from bedrock.declaration.content import CONTENT_CONFIG
from bedrock.declaration.member import MemberMixin
from bedrock.declaration.member.map import MemberMap


class ReturnClass(MemberMixin):
    registers: str


class ReturnTable(BaseModel):
    model_config = CONTENT_CONFIG

    classes: MemberMap[ReturnClass]


def test_keys_become_the_names_of_the_members_in_their_order() -> None:
    raw = {"classes": {"GENERAL": {"registers": "isa/registers/GENERAL/R0"}, "FLOAT": {"registers": "f"}}}
    table = ReturnTable.model_validate(raw)
    assert [(member.name, member.registers) for member in table.classes] == [
        ("GENERAL", "isa/registers/GENERAL/R0"),
        ("FLOAT", "f"),
    ]


@pytest.mark.parametrize(
    "classes",
    [
        pytest.param([{"name": "GENERAL", "registers": "r"}], id="list instead of an object"),
        pytest.param({"GENERAL": "r"}, id="value that is not an object"),
        pytest.param({"GENERAL": {"registers": "r", "width": 8}}, id="unknown key"),
        pytest.param({"GENERAL": {"name": "FLOAT", "registers": "r"}}, id="name inside the value"),
    ],
)
def test_malformed_member_map_is_rejected(classes: object) -> None:
    with pytest.raises(ValueError):
        ReturnTable.model_validate({"classes": classes})
