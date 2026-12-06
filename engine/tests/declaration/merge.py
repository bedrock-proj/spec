import copy
from typing import Annotated

import pydantic
import pytest
from pydantic import BaseModel

from bedrock.declaration.content import CONTENT_CONFIG, Items
from bedrock.declaration.member import MemberMixin
from bedrock.declaration.member.map import MemberMap
from bedrock.declaration.merge import MergeRule, merge_documents
from bedrock.declaration.set import Set


class _Overlay(MergeRule):
    """Lays one bit pattern over another of the same length. `_` is a blank; two letters must agree."""

    def merge(self, base: object, overlay: object) -> object:
        if not isinstance(base, str) or not isinstance(overlay, str) or len(base) != len(overlay):
            raise ValueError(f"cannot lay {overlay!r} over {base!r}")
        return "".join(_overlay_letter(below, above) for below, above in zip(base, overlay, strict=True))


def _overlay_letter(below: str, above: str) -> str:
    if below == "_":
        return above
    if above not in ("_", below):
        raise ValueError(f"{above!r} lands on {below!r}")
    return below


class Field(MemberMixin):
    letter: str
    description: str


class Layout(BaseModel):
    model_config = CONTENT_CONFIG

    pattern: Annotated[str, _Overlay()]
    fields: list[Field]


class ControlRegister(BaseModel):
    model_config = CONTENT_CONFIG

    description: str
    selector: int
    layout: Layout


class LayoutSlot(MemberMixin):
    description: str
    layout: Layout


class RegisterSlot(MemberMixin):
    # A field named `register` would shadow the `register` that a model class has, so the key is an alias.
    register_: str = pydantic.Field(alias="register")


class Frame(BaseModel):
    model_config = CONTENT_CONFIG

    align: int
    slots: list[LayoutSlot | RegisterSlot]


class Entry(MemberMixin):
    values: str


class Table(BaseModel):
    model_config = CONTENT_CONFIG

    sets: MemberMap[Entry]


class OptionalFields(BaseModel):
    model_config = CONTENT_CONFIG

    fields: list[Field] | None = None


class Places(BaseModel):
    model_config = CONTENT_CONFIG

    places: list[str]


def _uinfo() -> dict[str, object]:
    return {
        "description": "User-origin outer-event code.",
        "selector": 0x10F,
        "layout": {
            "pattern": "____EEEE",
            "fields": [{"name": "EVENT_CODE", "letter": "E", "description": "Code for the outer event."}],
        },
    }


def _cfi_uinfo() -> dict[str, object]:
    return {
        "layout": {
            "pattern": "_L______",
            "fields": [{"name": "SAVED_LANDING_PENDING", "letter": "L", "description": "LANDING_PENDING state."}],
        },
    }


def _frame() -> dict[str, object]:
    return {
        "align": 16,
        "slots": [
            {
                "name": "FRAME_CONTROL",
                "description": "Frame shape and saved STATUS.",
                "layout": {
                    "pattern": "SSSS____",
                    "fields": [{"name": "STATUS", "letter": "S", "description": "Saved STATUS value."}],
                },
            },
            {"name": "SAVED_PC", "register": "isa/registers/SPECIAL/PC"},
        ],
    }


def _cfi_frame() -> dict[str, object]:
    return {
        "slots": [
            {
                "name": "FRAME_CONTROL",
                "layout": {
                    "pattern": "______L_",
                    "fields": [
                        {"name": "SAVED_LANDING_PENDING", "letter": "L", "description": "Prior LANDING_PENDING state."}
                    ],
                },
            },
        ],
    }


def test_overlay_keeps_the_base_keys_it_leaves_out() -> None:
    result = merge_documents(ControlRegister, _uinfo(), _cfi_uinfo())
    assert isinstance(result.document, dict)
    assert result.document["description"] == "User-origin outer-event code."
    assert result.document["selector"] == 0x10F
    ControlRegister.model_validate(result.document)


def test_rule_on_the_type_merges_the_value() -> None:
    result = merge_documents(ControlRegister, _uinfo(), _cfi_uinfo())
    assert ControlRegister.model_validate(result.document).layout.pattern == "_L__EEEE"


def test_named_members_are_matched_by_name_and_new_ones_appended() -> None:
    result = merge_documents(ControlRegister, _uinfo(), _cfi_uinfo())
    fields = ControlRegister.model_validate(result.document).layout.fields
    assert [field.name for field in fields] == ["EVENT_CODE", "SAVED_LANDING_PENDING"]
    assert result.added == (("SAVED_LANDING_PENDING",),)


def test_matched_member_of_a_union_merges_as_the_type_its_base_validates_as() -> None:
    result = merge_documents(Frame, _frame(), _cfi_frame())
    frame_control, saved_pc = Frame.model_validate(result.document).slots
    assert isinstance(frame_control, LayoutSlot)
    assert frame_control.description == "Frame shape and saved STATUS."
    assert frame_control.layout.pattern == "SSSS__L_"
    assert [field.name for field in frame_control.layout.fields] == ["STATUS", "SAVED_LANDING_PENDING"]
    assert result.added == (("FRAME_CONTROL", "SAVED_LANDING_PENDING"),)
    assert saved_pc == RegisterSlot(name="SAVED_PC", register="isa/registers/SPECIAL/PC")


def test_member_map_entries_are_matched_by_key() -> None:
    base = {"sets": {"LOW": {"values": "0..3"}}}
    overlay = {"sets": {"LOW": {"values": "0..3"}, "HIGH": {"values": "4..7"}}}
    result = merge_documents(Table, base, overlay)
    assert result.document == {"sets": {"LOW": {"values": "0..3"}, "HIGH": {"values": "4..7"}}}
    assert result.added == (("HIGH",),)
    Table.model_validate(result.document)


def test_key_written_by_its_alias_merges_by_its_field() -> None:
    overlay = {"slots": [{"name": "SAVED_PC", "register": "isa/registers/SPECIAL/PC"}]}
    assert merge_documents(Frame, _frame(), overlay).document == _frame()


def test_member_map_entry_with_a_name_of_its_own_is_rejected() -> None:
    base = {"sets": {"LOW": {"name": "X", "values": "0..3"}}}
    overlay = {"sets": {"LOW": {"values": "0..3"}}}
    with pytest.raises(ValueError, match="sets.LOW: .*name of its own"):
        merge_documents(Table, base, overlay)


def test_union_merges_as_the_arm_its_base_validates_as_even_when_that_is_no_model() -> None:
    base = {"fields": [{"name": "EVENT_CODE", "letter": "E", "description": "Code."}]}
    overlay = {"fields": [{"name": "SAVED_LANDING_PENDING", "letter": "L", "description": "State."}]}
    result = merge_documents(OptionalFields, base, overlay)
    fields = OptionalFields.model_validate(result.document).fields
    assert fields is not None
    assert [field.name for field in fields] == ["EVENT_CODE", "SAVED_LANDING_PENDING"]
    assert result.added == (("SAVED_LANDING_PENDING",),)


def test_unequal_plain_values_are_rejected() -> None:
    with pytest.raises(ValueError, match="selector"):
        merge_documents(ControlRegister, _uinfo(), {"selector": 0x110})


def test_unnamed_list_on_both_sides_is_rejected() -> None:
    with pytest.raises(ValueError, match="places"):
        merge_documents(Places, {"places": ["GENERAL"]}, {"places": ["GENERAL", "FLOAT"]})


def test_error_names_its_place_from_the_outside_in() -> None:
    overlay = {"slots": [{"name": "FRAME_CONTROL", "layout": {"pattern": "T_______"}}]}
    with pytest.raises(ValueError, match="slots.FRAME_CONTROL.layout.pattern"):
        merge_documents(Frame, _frame(), overlay)


def test_inputs_are_left_unchanged() -> None:
    base, overlay = _frame(), _cfi_frame()
    base_copy, overlay_copy = copy.deepcopy(base), copy.deepcopy(overlay)
    merge_documents(Frame, base, overlay)
    assert (base, overlay) == (base_copy, overlay_copy)


class Selection(BaseModel):
    model_config = CONTENT_CONFIG

    values: Set[int]


def test_set_on_both_sides_merges_when_the_values_are_the_same() -> None:
    document = {"values": [1, {"start": 4, "end": 6}]}
    assert merge_documents(Selection, document, copy.deepcopy(document)).document == document


def test_set_on_both_sides_with_other_values_is_rejected() -> None:
    with pytest.raises(ValueError, match="values: the base has"):
        merge_documents(Selection, {"values": [1, 2]}, {"values": [1, 3]})


class Extra(MemberMixin):
    letter: str
    values: list[Field] = []


class Extended(BaseModel):
    model_config = CONTENT_CONFIG

    description: str
    extra: list[Extra] = []


def test_members_under_a_key_only_the_overlay_has_are_added() -> None:
    overlay = {"extra": [{"name": "E", "letter": "e", "values": [{"name": "V", "letter": "v", "description": "d"}]}]}
    result = merge_documents(Extended, {"description": "base"}, overlay)
    assert result.added == (("E",), ("E", "V"))
    Extended.model_validate(result.document)


class Group(MemberMixin):
    extra: list[Extra] = []


class Groups(BaseModel):
    model_config = CONTENT_CONFIG

    groups: list[Group]


def test_members_under_a_key_only_the_overlay_has_are_added_inside_a_matched_member() -> None:
    overlay = {"groups": [{"name": "G", "extra": [{"name": "E", "letter": "e"}]}]}
    assert merge_documents(Groups, {"groups": [{"name": "G"}]}, overlay).added == (("G", "E"),)


def test_members_of_an_added_member_map_entry_are_added() -> None:
    result = merge_documents(Table, {}, {"sets": {"LOW": {"values": "0..3"}}})
    assert result.added == (("LOW",),)


def test_plain_values_of_other_types_are_rejected() -> None:
    with pytest.raises(ValueError, match="selector"):
        merge_documents(ControlRegister, {**_uinfo(), "selector": True}, {"selector": 1})


@pytest.mark.parametrize(
    ("base", "overlay"),
    [
        pytest.param([{"name": "A", "letter": "a", "description": "d"}] * 2, [], id="base"),
        pytest.param([], [{"name": "A", "letter": "a", "description": "d"}] * 2, id="overlay"),
    ],
)
def test_two_members_of_one_name_are_rejected(base: list[object], overlay: list[object]) -> None:
    with pytest.raises(ValueError, match="'A' names two members"):
        merge_documents(Layout, {"pattern": "____", "fields": base}, {"fields": overlay})


class Codes(BaseModel):
    model_config = CONTENT_CONFIG

    codes: Items[Field]


def test_items_of_named_members_merge_by_name() -> None:
    base = {"codes": [{"name": "A", "letter": "a", "description": "d"}]}
    overlay = {"codes": [{"name": "A", "letter": "a"}, {"name": "B", "letter": "b", "description": "e"}]}
    result = merge_documents(Codes, base, overlay)
    assert [code.name for code in Codes.model_validate(result.document).codes] == ["A", "B"]
    assert result.added == (("B",),)
