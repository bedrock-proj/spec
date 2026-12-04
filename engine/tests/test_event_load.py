"""Loading events. Expected values come from manual chapter 14 (Tables 14-1 through 14-11, Figures 14-2 and 14-3)."""

from __future__ import annotations

import pytest
from conftest import MakeTree, Tree

from bedrock.errors import LoadError
from bedrock.event.kind import EVENT_CLASSES, FRAME_TYPES
from bedrock.isa import IsaSpec

EXCEPTION = "isa/event/classes/EXCEPTION"


@pytest.fixture
def tree(make_tree: MakeTree) -> Tree:
    return make_tree()


def test_classes_follow_table_14_1(spec: IsaSpec) -> None:
    classes = spec.base.content(EVENT_CLASSES)
    assert [(c.name, c.value, c.selector_policy) for c in classes] == [
        ("EXCEPTION", 0, "fixed"),
        ("INTERRUPT", 1, "identity"),
        ("NMI", 2, "source"),
    ]


def test_event_codes_follow_table_14_2(spec: IsaSpec) -> None:
    exception = spec.registry.get(EXCEPTION)
    codes = {event.name: exception.code(event) for event in exception.events}
    assert codes["SINGLE_STEP"] == 0x00 and codes["SYSTEM_CALL"] == 0x03 and codes["DIVIDE_BY_ZERO"] == 0x04
    assert codes["INVALID_OPCODE"] == 0x10 and codes["MACHINE_CHECK"] == 0x7C
    assert codes["FLOATING_POINT_EXCEPTION"] == 0x60 and codes["VECTOR_ELEMENT_INDEX_OUT_OF_RANGE"] == 0x51
    assert (codes["INDIRECT_LANDING_VIOLATION"], codes["RETURN_AUTHENTICATION_FAILURE"]) == (0x44, 0x45)
    assert spec.registry.get(f"{EXCEPTION}/FLOATING_POINT_EXCEPTION") is not None
    assert spec.registry.origin(f"{EXCEPTION}/FLOATING_POINT_EXCEPTION") == "isa/extensions/FP"


def test_frame_header_follows_figure_14_2(spec: IsaSpec) -> None:
    frame = spec.registry.get("isa/event/FRAME")
    placed, size = frame.layout()
    assert size == 64 and [(unit.name, unit.offset) for unit in placed][::2] == [
        ("FRAME_CONTROL", 0x00),
        ("SAVED_PC", 0x10),
        ("SAVED_CS", 0x20),
        ("SAVED_SS", 0x30),
    ]
    control = spec.registry.get("isa/event/FRAME#FRAME_CONTROL")
    assert [(field.name, control.layout.run(letter).lsb) for letter, field in control.fields.labelled()] == [
        ("STATUS", 48),
        ("FLAGS", 32),
        ("SAVED_DFA", 12),
        ("FRAME_TYPE", 8),
        ("FRAME_SIZE", 0),
        # CFI adds its field in reserved bit 13.
        ("SAVED_LANDING_PENDING", 13),
    ]


def test_frame_types_follow_table_14_6(spec: IsaSpec) -> None:
    types = spec.base.content(FRAME_TYPES)
    assert [
        (
            t.name,
            t.code,
            t.payload_bytes,
            t.allocated_bytes,
            t.total_bytes(64),
            t.frame_size(64),
            t.payload_slots[-1].get().name if t.payload_slots else None,
        )
        for t in types
    ] == [
        ("BASIC", 0, 0, 0, 64, 8, None),
        ("ERROR", 1, 8, 16, 80, 10, "ERROR_CODE"),
        ("PAGE", 2, 24, 32, 96, 12, "FAULT_LINEAR"),
        ("AUXILIARY", 3, 32, 32, 96, 12, "EVENT_AUX"),
    ]


def test_error_codes_follow_section_14_7(spec: IsaSpec) -> None:
    page = spec.registry.get(f"{EXCEPTION}/PAGE_NOT_PRESENT").error_layout
    assert page.path == "isa/event/error_codes/PAGE_ERROR_CODE"
    assert (page.layout.run("C").lsb, page.layout.run("V").lsb, page.layout.run("Z").lsb) == (8, 12, 27)
    machine = spec.registry.get(f"{EXCEPTION}/MACHINE_CHECK").error_layout
    assert machine.path == f"{EXCEPTION}/MACHINE_CHECK/MACHINE_CHECK_ERROR_CODE"
    assert spec.registry.get(f"{machine.path}/SEVERITY").values["FATAL"] == 2
    assert spec.registry.get(f"{EXCEPTION}/SYSTEM_CALL").error_layout is None


def test_saved_pc_follows_section_14_1(spec: IsaSpec) -> None:
    # Manual 14.1: a fault saves the faulting instruction and a trap saves the following instruction.
    saved = {
        name: spec.registry.get(f"{EXCEPTION}/{name}").saved_pc.value
        for name in ("PAGE_NOT_PRESENT", "SYSTEM_CALL", "SINGLE_STEP", "EVENT_FRAME_STORE_FAILURE", "MACHINE_CHECK")
    }
    assert saved == {
        "PAGE_NOT_PRESENT": "instruction",
        "SYSTEM_CALL": "following",
        "SINGLE_STEP": "following",
        "EVENT_FRAME_STORE_FAILURE": "failed_delivery",
        "MACHINE_CHECK": "error_code",
    }


def test_decode_default_events(spec: IsaSpec) -> None:
    assert spec.registry.get("isa/OPCODE_SPACE").default_event.get().name == "INVALID_OPCODE"
    assert spec.registry.get("isa/extensions/VECTOR/VEA").default_event.get().name == "INVALID_ADDRESSING_FORM"


def test_selectors_do_not_repeat_in_a_class(tree: Tree) -> None:
    tree.replace("isa/event/classes/exception/divide_by_zero/event.yaml", "selector: 0x04", "selector: 0x03")
    with pytest.raises(LoadError, match="key 0x3 in isa/event/classes/EXCEPTION numbers"):
        tree.load()


def test_selector_is_24_bits(tree: Tree) -> None:
    tree.replace("isa/event/classes/exception/divide_by_zero/event.yaml", "selector: 0x04", "selector: 0x1000000")
    with pytest.raises(LoadError, match="is not a 24-bit number"):
        tree.load()


def test_error_code_goes_with_a_payload(tree: Tree) -> None:
    tree.replace("isa/event/classes/exception/system_call/event.yaml", "frame_types/BASIC", "frame_types/ERROR")
    with pytest.raises(LoadError, match="SYSTEM_CALL: an event has an error code exactly when"):
        tree.load()


def test_own_error_code_needs_its_file(tree: Tree) -> None:
    (tree.root / "isa/event/classes/exception/machine_check/error_code.yaml").unlink()
    with pytest.raises(LoadError, match="MACHINE_CHECK names error_code, which does not exist"):
        tree.load()


def test_the_keys_of_an_own_error_code_are_checked(tree: Tree) -> None:
    tree.replace("isa/event/classes/exception/machine_check/source.yaml", "{value: 1,", "{value: 0,")
    with pytest.raises(LoadError, match="key 0x0 in .*MACHINE_CHECK_ERROR_CODE/SOURCE numbers conflicts"):
        tree.load()


def test_only_a_fixed_class_declares_events(tree: Tree) -> None:
    tree.write("isa/event/classes/interrupt/event.yaml", "- tick\n")
    tree.write(
        "isa/event/classes/interrupt/tick/event.yaml",
        "name: TICK\ndescription: t\nselector: 1\nframe_type: isa/event/frame_types/BASIC\nsaved_pc: instruction\n",
    )
    with pytest.raises(
        LoadError, match="INTERRUPT: only a class whose selectors this specification assigns declares events"
    ):
        tree.load()


def test_a_class_without_events_gives_a_frame_type(tree: Tree) -> None:
    tree.replace("isa/event/classes/nmi/class.yaml", "frame_type: isa/event/frame_types/BASIC\n", "")
    with pytest.raises(LoadError, match=r"(?s)nmi/class.yaml: .*SuppliedClass\nframe_type\n  Field required"):
        tree.load()


def test_a_class_frame_type_has_no_payload(tree: Tree) -> None:
    tree.replace("isa/event/classes/nmi/class.yaml", "frame_types/BASIC", "frame_types/ERROR")
    with pytest.raises(LoadError, match="NMI: the frame type of a class without events has no payload"):
        tree.load()


def test_a_fixed_class_gives_frame_types_in_its_events(tree: Tree) -> None:
    tree.replace(
        "isa/event/classes/exception/class.yaml",
        "selector_policy: fixed\n",
        "selector_policy: fixed\nframe_type: isa/event/frame_types/BASIC\n",
    )
    with pytest.raises(
        LoadError, match=r"(?s)exception/class.yaml: .*AssignedClass\nframe_type\n  Extra inputs are not permitted"
    ):
        tree.load()


def test_a_selector_policy_the_manual_does_not_define(tree: Tree) -> None:
    tree.replace("isa/event/classes/nmi/class.yaml", "selector_policy: source", "selector_policy: posted")
    with pytest.raises(LoadError, match="selector_policy 'posted' is not one of fixed, identity, source"):
        tree.load()


def test_payload_slot_is_one_of_the_frame(tree: Tree) -> None:
    tree.replace(
        "isa/event/frame.yaml",
        "  - {name: SAVED_XS, register: isa/registers/SEGMENT/XS}",
        '  - {name: HEADER_SLOT, description: "A header slot."}',
    )
    tree.replace("isa/event/frame_types/error/frame_type.yaml", "FRAME#ERROR_CODE", "FRAME#HEADER_SLOT")
    with pytest.raises(LoadError, match="isa/event/FRAME#HEADER_SLOT is not a payload slot"):
        tree.load()


def test_event_names_are_unique_across_units(tree: Tree) -> None:
    tree.replace(
        "isa/extensions/vector/event/classes/exception/vector_loop_offset_out_of_range/event.yaml",
        "name: VECTOR_LOOP_OFFSET_OUT_OF_RANGE",
        "name: DIVIDE_BY_ZERO",
    )
    with pytest.raises(LoadError, match="DIVIDE_BY_ZERO"):
        tree.load()
