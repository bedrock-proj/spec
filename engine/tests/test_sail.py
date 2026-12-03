"""The Sail model and what the document shows of it: Operation bodies and the Sail Helpers areas (U-221, U-222)."""

from __future__ import annotations

from typing import Any

import pytest
from sail_scenarios import (
    ALL_EXTENSIONS,
    ENTRY_STATE,
    FETCH_STATE,
    PAGED,
    STEP_STATE,
    encoded,
    execute_in_mode,
    instruction_record,
    store,
)

from bedrock.errors import LoadError


def _areas(reference: Any) -> Any:
    return {area.title: area for area in reference.areas(reference.operations.values())}


def test_an_operation_is_the_function_body_and_its_helper_calls(shared_tree: Any) -> None:
    tree = shared_tree(["add"])
    operation = tree.reference().operations["isa/instructions/ADD"]
    assert operation.body == "write(dst, read_for_update(dst) + read(src))"
    assert [(use.name, use.start, use.end) for use in operation.uses] == [
        ("write", 0, 5),
        ("read_for_update", 11, 26),
        ("read", 34, 38),
    ]


def test_an_indented_body_keeps_its_relative_indentation(shared_tree: Any) -> None:
    tree = shared_tree(["vziplo"])
    operation = tree.reference().operations["isa/extensions/VECTOR/instructions/VZIPLO"]
    lines = operation.body.split("\n")
    assert lines[0] == "let count = element_count(size);"
    assert lines[7] == "  if active[2 * i] then result[2 * i] = first[i];"
    for use in operation.uses:
        assert operation.body[use.start : use.end] == use.name


def test_a_parameter_is_an_operand_of_the_instruction(make_tree: Any) -> None:
    tree = make_tree(["add"])
    tree.replace("isa/instructions/add/instruction.sail", "src", "source")
    with pytest.raises(LoadError, match="names source, which is not an operand of the instruction"):
        tree.reference()


def test_a_called_helper_has_an_entry(make_tree: Any) -> None:
    tree = make_tree(["jcc"])
    tree.replace("isa/condition_code.sail", '$[sail_helper "Conditions"]\n', "")
    with pytest.raises(LoadError, match="call condition_holds, which have no"):
        tree.reference()


def test_a_called_library_function_has_an_entry(make_tree: Any) -> None:
    # U-222: a function of the Sail library has no val in the model, so a body that calls it calls a function without
    # a Sail Helpers entry.
    tree = make_tree(["add"])
    tree.replace("isa/instructions/add/instruction.sail", "  write(", "  let _ = ediv_int(size, 2);\n  write(")
    with pytest.raises(LoadError, match="call ediv_int, which have no"):
        tree.reference()


def test_a_marked_function_that_no_body_calls_is_not_shown(shared_tree: Any) -> None:
    tree = shared_tree(["add"])
    reference = tree.reference()
    shown = {entry.name for area in reference.areas(reference.operations.values()) for entry in area.entries}
    assert "condition_holds" not in shown and "read" in shown


def test_a_helper_type_precedes_the_helpers_of_its_area(shared_tree: Any) -> None:
    tree = shared_tree(["jcc"])
    entries = _areas(tree.reference())["Conditions"].entries
    assert [(entry.name, entry.is_type) for entry in entries] == [("CONDITION_CODE", True), ("condition_holds", False)]
    assert entries[1].declaration == "val condition_holds : CONDITION_CODE -> bool"


def test_a_helper_has_prose_when_its_file_exists(make_tree: Any) -> None:
    tree = make_tree(["jcc"])
    prose = "isa/chapters/instruction_reference/sail_helpers/zero_extend.tex"
    tree.write(prose, "The high bits are zero.\n")
    (tree.root / "isa/chapters/instruction_reference/sail_helpers/read.tex").unlink()
    entries = [entry for area in _areas(tree.reference()).values() for entry in area.entries]
    found = {entry.name: entry.prose for entry in entries}
    assert (found["zero_extend"], found["read"]) == (prose, None)


def test_the_areas_of_some_operations_hold_only_the_helpers_they_call(shared_tree: Any) -> None:
    tree = shared_tree(["jcc", "call"])
    reference = tree.reference()
    areas = reference.areas([reference.operations["isa/instructions/Jcc"]])
    assert [(area.title, [entry.name for entry in area.entries]) for area in areas] == [
        ("Values", ["zero_extend"]),
        ("Operands", ["operand_width", "operand", "read"]),
        ("Instructions", ["indirect_transfer", "set_next_pc"]),
        ("Conditions", ["CONDITION_CODE", "condition_holds"]),
    ]


def test_two_enumerations_do_not_share_a_constructor(make_tree: Any) -> None:
    tree = make_tree(["add"])
    # A row's constructor is qualified by its table, an event's is its name; the two can still meet.
    tree.replace(
        "isa/event/classes/exception/single_step/event.yaml", "name: SINGLE_STEP", "name: MEMORY_ORDER_RELAXED"
    )
    with pytest.raises(LoadError, match="Sail constructor MEMORY_ORDER_RELAXED is also in"):
        tree.reference()


def test_a_write_to_a_read_only_control_register_names_no_control_register(shared_tree: Any) -> None:
    # U-193: WRCR has no control register at the selector of ICAP, and the register keeps its value.
    tree = shared_tree(["wrcr"])
    scenario = """
        val scenario : unit -> bool
        function scenario() = {
          ICAP = Mk_ICAP_value(0x0000000000000010);
          try {
            write_control_register(0x0300, 0x0000000000000020);
            false
          } catch {
            Event(INVALID_CONTROL_SELECTOR, _) => ICAP.bits == 0x0000000000000010,
            _ => false
          }
        }
    """
    assert tree.evaluate(scenario, "scenario()") == "true"


def test_a_write_to_itop_names_no_control_register(shared_tree: Any) -> None:
    # U-264: ITOP is read-only by its declaration, as ICAP is.
    tree = shared_tree(["wrcr"])
    scenario = """
        val scenario : unit -> event
        function scenario() = {
          try { write_control_register(0x0302, 0x0000000000000001); SINGLE_STEP } catch { Event(raised, _) => raised }
        }
    """
    assert tree.evaluate(scenario, "scenario()") == "INVALID_CONTROL_SELECTOR"


def test_a_read_only_control_register_declares_no_write_hook(make_tree: Any) -> None:
    tree = make_tree(["wrcr"])
    tree.write(
        "isa/control_registers/icap/control_register.sail",
        "val validate_ICAP : bits(64) -> unit\nfunction validate_ICAP(value) = ()\n",
    )
    with pytest.raises(LoadError, match="ICAP: a read-only control register declares validate_ICAP"):
        tree.reference()


def test_a_write_to_idata_through_bank_zero_names_no_control_register(shared_tree: Any) -> None:
    # U-193: IDATA is read-only while ISEL.BANK is zero.
    tree = shared_tree(["wrcr"])
    scenario = """
        val scenario : unit -> event
        function scenario() = {
          ISEL = Mk_ISEL_value(0x0000000000000000);
          try { write_control_register(0x0304, 0x0000000000000002); SINGLE_STEP } catch { Event(raised, _) => raised }
        }
    """
    assert tree.evaluate(scenario, "scenario()") == "INVALID_CONTROL_SELECTOR"


def test_a_write_to_idata_with_the_bit_of_identity_zero_raises_reserved_control_bits(shared_tree: Any) -> None:
    # U-215: the bit of identity zero is a reserved bit that the description of IDATA names.
    tree = shared_tree(["wrcr"])
    scenario = """
        val scenario : unit -> event
        function scenario() = {
          ICAP = Mk_ICAP_value(0x00000000000000FF);
          ISEL = Mk_ISEL_value(0x0000000000040000);
          try { write_control_register(0x0304, 0x0000000000000001); SINGLE_STEP } catch { Event(raised, _) => raised }
        }
    """
    assert tree.evaluate(scenario, "scenario()") == "RESERVED_CONTROL_BITS"


def test_the_flags_write_of_an_instruction_follows_its_flags_effects(shared_tree: Any) -> None:
    # U-119: CMPXCHG declares Z computed and N, C and V zero; the body gives only the value of Z.
    tree = shared_tree(["cmpxchg"])
    scenario = """
        val scenario : unit -> bits(16)
        function scenario() = {
          FLAGS = Mk_FLAGS_value(0x0007);
          write_flags_CMPXCHG(0b1);
          FLAGS.bits
        }
    """
    assert tree.evaluate(scenario, "scenario()") == "0x0008"


def test_a_relative_jcc_moves_to_its_address_plus_the_displacement(shared_tree: Any) -> None:
    # U-221: the target of a relative form is the address of the Jcc instruction plus the displacement.
    tree = shared_tree(["jcc"])
    scenario = """
        val scenario : unit -> bits(64)
        function scenario() = {
          PC = 0x0000000000001000;
          FLAGS = Mk_FLAGS_value(0x0008);
          Jcc(64, CONDITION_CODE_EQ, Relative(0x0000000000000010));
          next_pc
        }
    """
    assert tree.evaluate(scenario, "scenario()") == "0x0000000000001010"


def test_vziplo_with_fewer_than_two_elements_raises_reserved_instruction_encoding(shared_tree: Any) -> None:
    # vector/interleave: with VLEN 64, Q elements are one, so VZIPLO.Q raises the event and keeps its destination.
    tree = shared_tree(["vziplo"])
    scenario = """
        val scenario : unit -> bool
        function scenario() = {
          max_vlen_log2_quadwords = 1;
          VSTATUS = Mk_VSTATUS_value(sail_zeros(16));
          let before = V1;
          try {
            VZIPLO(64, PREDICATE(ref P0), VECTOR(ref V2), VECTOR(ref V1));
            false
          } catch {
            Event(RESERVED_INSTRUCTION_ENCODING, _) => V1 == before,
            _ => false
          }
        }
    """
    assert tree.evaluate(scenario, "scenario()") == "true"


def test_vziplo_interleaves_the_lower_elements_of_its_inputs(shared_tree: Any) -> None:
    # vector/interleave: with VLEN 128, VZIPLO.Q gives the lower element of the old destination, then that of Vn.
    tree = shared_tree(["vziplo"])
    scenario = """
        val scenario : unit -> bits(128)
        function scenario() = {
          max_vlen_log2_quadwords = 1;
          VSTATUS = Mk_VSTATUS_value(0x0001);
          V1 = sail_zero_extend(0x0000000000000002_0000000000000001, sizeof(VECTOR_width));
          V2 = sail_zero_extend(0x0000000000000004_0000000000000003, sizeof(VECTOR_width));
          P0 = sail_ones(sizeof(PREDICATE_width));
          VZIPLO(64, PREDICATE(ref P0), VECTOR(ref V2), VECTOR(ref V1));
          V1[127 .. 0]
        }
    """
    assert tree.evaluate(scenario, "scenario()") == "0x00000000000000030000000000000001"


def test_a_translated_window_adds_the_base_and_checks_the_span(shared_tree: Any) -> None:
    # The Segment Pre-Translation example: base 0x10000 and span 0x4000.
    tree = shared_tree(["add"])
    scenario = """
        val scenario : unit -> (bits(64), event)
        function scenario() = {
          pabits = 40;
          PTCR = Mk_PTCR_value(sail_zeros(64));
          DS = Mk_SEGMENT_value(0x0000000000011400);
          let _ = emulator_write(64, 0x0000000000010100, 8, 0x1122334455667788);
          let value : bits(64) = read_memory(implicit_location(ref DS, 0x0000000000000100));
          let raised : event = try {
            let _ : bits(64) = read_memory(implicit_location(ref DS, 0x0000000000003FFC));
            SINGLE_STEP
          } catch { Event(found, _) => found };
          (value, raised)
        }
    """
    assert tree.evaluate(scenario, "scenario()") == "(0x1122334455667788, SEGMENT_BOUNDS_VIOLATION)"


def _segment_access(segment: str, offset: str, bytes_: int = 8) -> str:
    """A scenario whose result is the linear address of an access of bytes_ bytes at offset through DS, or the event
    that the access raises.
    """
    return f"""
        val scenario : unit -> option(bits(64))
        function scenario() = {{
          DS = Mk_SEGMENT_value({segment});
          try {{ Some(segment_linear_address(implicit_location(ref DS, {offset}), {bytes_})) }}
          catch {{ Event(SEGMENT_BOUNDS_VIOLATION, _) => None() }}
        }}
    """


@pytest.mark.parametrize(
    ("segment", "offset", "bytes_", "linear"),
    [
        # A window: base 0x10000, span 0x4000. An access whose offsets wrap past 2^64 - 1 leaves the span.
        ("0x0000000000011400", "0x0000000000000100", 8, "Some(0x0000000000010100)"),
        ("0x0000000000011400", "0xFFFFFFFFFFFFFFFC", 8, "None(())"),
        # A window with span 2^64: offset 2^64 - 4 reaches base - 4.
        ("0x0000000000013FFE", "0xFFFFFFFFFFFFFFFC", 4, "Some(0x000000000000FFFC)"),
        # The same window at base 0 takes every offset unchanged.
        ("0x0000000000003FFE", "0xFFFFFFFFFFFFFFFC", 8, "Some(0xFFFFFFFFFFFFFFFC)"),
        # A disabled segment takes no offset, whatever B is.
        ("0x0000000000000000", "0x0000000000000000", 1, "None(())"),
        ("0x0000000000000001", "0x0000000000000100", 8, "None(())"),
        # Upward bounds-only from 2^64 - 16 KiB with span 32 KiB covers the bytes on both sides of the wrap.
        ("0xFFFFFFFFFFFFD501", "0xFFFFFFFFFFFFFFFC", 8, "Some(0xFFFFFFFFFFFFFFFC)"),
        # Downward bounds-only below base 0x20000 with span 16 KiB.
        ("0x0000000000020003", "0x000000000001FFF8", 8, "Some(0x000000000001FFF8)"),
        ("0x0000000000020003", "0x000000000001C000", 8, "Some(0x000000000001C000)"),
        ("0x0000000000020003", "0x000000000001FFFC", 8, "None(())"),
        ("0x0000000000020003", "0x000000000001BFFC", 8, "None(())"),
        # Downward bounds-only to zero below base 0x20000.
        ("0x0000000000020501", "0x0000000000000000", 8, "Some(0x0000000000000000)"),
        ("0x0000000000020501", "0x000000000001FFF8", 8, "Some(0x000000000001FFF8)"),
        ("0x0000000000020501", "0x000000000001FFFC", 8, "None(())"),
    ],
)
def test_segment_pre_translation_checks_each_byte_modulo_2_64(
    shared_tree: Any, segment: str, offset: str, bytes_: int, linear: str
) -> None:
    tree = shared_tree(["add"])
    assert tree.evaluate(_segment_access(segment, offset, bytes_), "scenario()") == linear


@pytest.mark.parametrize(
    ("value", "valid"),
    [
        ("0x0000000000000000", "true"),
        ("0x0000000000000001", "true"),
        ("0x0000000000020002", "false"),  # E = 0, M = 1, B = 0
        ("0x0000000000020101", "false"),  # E = 1, M = 0, B = 1
        ("0x0000000000020500", "false"),  # E = 5, M = 0, B = 0
        ("0x0000000000020501", "true"),  # E = 5, M = 0, B = 1
        ("0xFFFFFFFFFFFFD501", "true"),  # an upward range past 2^64 - 1
    ],
)
def test_a_segment_value_is_valid_unless_it_is_reserved(shared_tree: Any, value: str, valid: str) -> None:
    tree = shared_tree(["add"])
    assert tree.evaluate("", f"valid_segment(Mk_SEGMENT_value({value}))") == valid


@pytest.mark.parametrize(
    ("bits", "expression", "expected"),
    [
        # Flags of an Integer Result: the two CMP examples, B lhs - rhs.
        (8, "integer_subtract(0x01, 0x02, 0b0)", "(0xFF, 0b0, 0b1, 0b1, 0b0)"),
        (8, "integer_subtract(0x80, 0x01, 0b0)", "(0x7F, 0b0, 0b0, 0b0, 0b1)"),
        # Integers: an L addition of 0xFFFFFFFF and 1 gives 0, with a carry out.
        (32, "integer_add(0xFFFFFFFF, 0x00000001, 0b0)", "(0x00000000, 0b1, 0b0, 0b1, 0b0)"),
        # The incoming carry is part of the exact sum: 0x7F + 0x00 + 1 leaves the signed B range.
        (8, "integer_add(0x7F, 0x00, 0b1)", "(0x80, 0b0, 0b1, 0b0, 0b1)"),
    ],
)
def test_an_integer_addition_or_subtraction_computes_its_flags_from_the_exact_result(
    shared_tree: Any, bits: int, expression: str, expected: str
) -> None:
    tree = shared_tree(["add"])
    scenario = f"""
        val scenario : unit -> (bits({bits}), bits(1), bits(1), bits(1), bits(1))
        function scenario() = {{
          let result = {expression};
          (result.value, result.Z, result.N, result.C, result.V)
        }}
    """
    assert tree.evaluate(scenario, "scenario()") == expected


@pytest.mark.parametrize(
    ("expression", "expected"),
    [
        # Bit Fields: position 4 and width 8 in the W value 0xABCD.
        ("bitfield_unsigned(0xABCD, 4, 8)", "0x00BC"),
        ("bitfield_signed(0xABCD, 4, 8)", "0xFFBC"),
        ("bitfield_insert(0xABCD, 4, 8, 0x0012)", "0xA12D"),
    ],
)
def test_a_bit_field_operation_gives_the_value_that_the_data_formats_chapter_gives(
    shared_tree: Any, expression: str, expected: str
) -> None:
    tree = shared_tree(["add"])
    scenario = f"""
        val scenario : unit -> bits(16)
        function scenario() = {expression}
    """
    assert tree.evaluate(scenario, "scenario()") == expected


def _rdcr(setup: str, selector: str) -> str:
    """A scenario that makes setup, then reads the control register at selector; it gives the event or SINGLE_STEP,
    and the value read.
    """
    return f"""
        val scenario : unit -> (event, bits(64))
        function scenario() = {{
          pabits = 40;
          PTCR = Mk_PTCR_value(sail_zeros(64));
          {setup}
          var value : bits(64) = sail_zeros(64);
          let raised : event = try {{
            value = read_control_register({selector});
            SINGLE_STEP
          }} catch {{ Event(found, _) => found }};
          (raised, value)
        }}
    """


@pytest.mark.parametrize(
    ("setup", "selector", "expected"),
    [
        ("", "0x7FFF", "(INVALID_CONTROL_SELECTOR, 0x0000000000000000)"),  # an unassigned selector
        # A value that WRCR wrote reads back.
        ("write_control_register(0x0301, 0x0000000000000011);", "0x0301", "(SINGLE_STEP, 0x0000000000000011)"),
        # Reserved Bits: a reserved bit reads as zero, also when the stored value holds a one in it.
        ("PTCR = Mk_PTCR_value(sail_ones(64));", "0x0000", "(SINGLE_STEP, 0x00FFFFFFFFFFC00F)"),
    ],
)
def test_rdcr_reads_the_control_register_at_the_selector(
    shared_tree: Any, setup: str, selector: str, expected: str
) -> None:
    tree = shared_tree(["add"])
    assert tree.evaluate(_rdcr(setup, selector), "scenario()") == expected


_INTERRUPT_FILE = (
    "ICAP = Mk_ICAP_value(0x00000000000000FF); ITHRESH = Mk_ITHRESH_value(sail_zeros(64));"
    " interrupt_pending = [|0x000003, 0x000005|]; interrupt_enabled = [|0x000005|];"
)


@pytest.mark.parametrize(
    ("bank", "expected"),
    [
        ("0b00", "0x0000000000000028"),  # bank zero: the pending bits of identities 3 and 5
        ("0b01", "0x0000000000000000"),  # bank one reads as zero
        ("0b11", "0x0000000000000020"),  # bank three: the enable bit of identity 5
    ],
)
def test_idata_reads_the_word_that_its_bank_selects(shared_tree: Any, bank: str, expected: str) -> None:
    tree = shared_tree(["add"])
    setup = f"{_INTERRUPT_FILE} ISEL = [Mk_ISEL_value(sail_zeros(64)) with BANK = {bank}];"
    assert tree.evaluate(_rdcr(setup, "0x0304"), "scenario()") == f"(SINGLE_STEP, {expected})"


def test_itop_reads_the_lowest_eligible_identity(shared_tree: Any) -> None:
    # ITOP: identity 3 is pending but not enabled; identity 5 is pending and enabled.
    tree = shared_tree(["add"])
    assert tree.evaluate(_rdcr(_INTERRUPT_FILE, "0x0302"), "scenario()") == "(SINGLE_STEP, 0x0000000000000005)"


def test_wrcr_to_ecs_rejects_a_reserved_segment_value(shared_tree: Any) -> None:
    tree = shared_tree(["add"])
    scenario = """
        val scenario : unit -> (event, bits(64))
        function scenario() = {
          ECS = Mk_SEGMENT_value(0x0000000000000001);
          let raised : event = try {
            write_control_register(0x0111, 0x0000000000020002);
            SINGLE_STEP
          } catch { Event(found, _) => found };
          (raised, ECS.bits)
        }
    """
    assert tree.evaluate(scenario, "scenario()") == "(INVALID_CONTROL_VALUE, 0x0000000000000001)"


@pytest.mark.parametrize(
    ("register", "selector", "value"),
    [
        ("SSS", "0x0200", "0x0000000000020002"),
        ("ISS", "0x0210", "0x0000000000020101"),
        ("FSS", "0x0220", "0x0000000000020500"),
        ("DSS", "0x0230", "0x0000000000020002"),
        ("SSP", "0x0201", "0x0000000000010020"),
        ("ISP", "0x0211", "0x0000000000010001"),
        ("FSP", "0x0221", "0x0000000000010008"),
        ("DSP", "0x0231", "0x000000000001003F"),
    ],
)
def test_wrcr_to_an_event_stack_register_rejects_a_value_it_does_not_accept(
    shared_tree: Any, register: str, selector: str, value: str
) -> None:
    tree = shared_tree(["add"])
    kept = "Mk_SEGMENT_value(0x0000000000000001)" if register.endswith("SS") else "0x0000000000010000"
    read = f"{register}.bits" if register.endswith("SS") else register
    scenario = f"""
        val scenario : unit -> (event, bits(64))
        function scenario() = {{
          {register} = {kept};
          let raised : event = try {{
            write_control_register({selector}, {value});
            SINGLE_STEP
          }} catch {{ Event(found, _) => found }};
          (raised, {read})
        }}
    """
    kept_bits = "0x0000000000000001" if register.endswith("SS") else "0x0000000000010000"
    assert tree.evaluate(scenario, "scenario()") == f"(INVALID_CONTROL_VALUE, {kept_bits})"


def test_wrcr_to_an_event_stack_top_takes_a_64_byte_aligned_value(shared_tree: Any) -> None:
    tree = shared_tree(["add"])
    scenario = """
        val scenario : unit -> bits(64)
        function scenario() = {
          write_control_register(0x0201, 0x0000000000010040);
          SSP
        }
    """
    assert tree.evaluate(scenario, "scenario()") == "0x0000000000010040"


@pytest.mark.parametrize(
    "value",
    ["0x0000000000001008", "0x0000010000000000"],  # not 16-byte aligned; at 2^40 past PABITS 40, not executable
)
def test_wrcr_to_epc_rejects_an_address_that_is_not_an_entry_address(shared_tree: Any, value: str) -> None:
    tree = shared_tree(["add"])
    scenario = f"""
        val scenario : unit -> (event, bits(64))
        function scenario() = {{
          pabits = 40;
          PTCR = Mk_PTCR_value(sail_zeros(64));
          ECS = Mk_SEGMENT_value(0x0000000000003FFE);
          EPC = 0x0000000000001000;
          let raised : event = try {{
            write_control_register(0x0110, {value});
            SINGLE_STEP
          }} catch {{ Event(found, _) => found }};
          (raised, EPC)
        }}
    """
    assert tree.evaluate(scenario, "scenario()") == "(INVALID_CONTROL_VALUE, 0x0000000000001000)"


def test_wrcr_to_epc_takes_a_noncanonical_offset_whose_linear_address_is_canonical(shared_tree: Any) -> None:
    # A window ECS at base 2^63 with an unlimited span: offset 0x8000000000812340 is noncanonical, and its linear
    # address 0x812340 is canonical and maps through an L2 leaf with PFN 0x200 and AM RX.
    tree = shared_tree(["add"])
    scenario = """
        val scenario : unit -> bits(64)
        function scenario() = {
          pabits = 40;
          STATUS = Mk_STATUS_value(0x0010);
          descriptor_write(1048576, 0x000000000010403F);
          descriptor_write(1064968, 0x0000000000800011);
          PTCR = Mk_PTCR_value(0x0000000000100005);
          ECS = Mk_SEGMENT_value(0x8000000000003FFE);
          write_control_register(0x0110, 0x8000000000812340);
          EPC
        }
    """
    assert tree.evaluate(scenario, "scenario()") == "0x8000000000812340"


_RESERVED_SEGMENT = "Mk_SEGMENT_value(0x0000000000020002)"  # E = 0, M = 1, B = 0


def _wrcr(setup: str, selector: str, value: str, read: str) -> str:
    """A scenario that makes setup, then a WRCR of value to selector; it gives the event or SINGLE_STEP, and read."""
    return f"""
        val scenario : unit -> (event, bits(64))
        function scenario() = {{
          pabits = 40;
          PTCR = Mk_PTCR_value(sail_zeros(64));
          {setup}
          let raised : event = try {{
            write_control_register({selector}, {value});
            SINGLE_STEP
          }} catch {{ Event(found, _) => found }};
          (raised, {read})
        }}
    """


@pytest.mark.parametrize(
    ("setup", "value"),
    [
        (f"UDS = {_RESERVED_SEGMENT};", "0x0000000100000000"),  # a reserved user segment value
        ("", "0x0000000100100000"),  # saved STATUS with PM set
        ("", "0x0000000180000000"),  # saved STATUS with its reserved bit 15 set
    ],
)
def test_wrcr_that_sets_uctl_v_rejects_an_invalid_candidate_bank(shared_tree: Any, setup: str, value: str) -> None:
    tree = shared_tree(["add"])
    scenario = _wrcr(f"UCTL = Mk_UCTL_value(sail_zeros(64)); {setup}", "0x010E", value, "UCTL.bits")
    assert tree.evaluate(scenario, "scenario()") == "(INVALID_CONTROL_VALUE, 0x0000000000000000)"


@pytest.mark.parametrize(
    ("max_id", "word", "expected"),
    [
        # ICAP.MAX_ID 63: word 0 holds the identities 1 through 63, and word 1 (64 through 127) holds none.
        ("0x00003F", "0x0000000000000000", "(SINGLE_STEP, 0x0000000000000000)"),
        ("0x00003F", "0x0000000000000001", "(INVALID_CONTROL_VALUE, 0x0000000000000000)"),
        # ICAP.MAX_ID 64: word 1 holds identity 64.
        ("0x000040", "0x0000000000000001", "(SINGLE_STEP, 0x0000000000000001)"),
    ],
)
def test_wrcr_to_isel_requires_a_word_with_an_implemented_identity(
    shared_tree: Any, max_id: str, word: str, expected: str
) -> None:
    tree = shared_tree(["add"])
    setup = f"ISEL = Mk_ISEL_value(sail_zeros(64)); ICAP = Mk_ICAP_value(sail_zero_extend({max_id}, 64));"
    assert tree.evaluate(_wrcr(setup, "0x0303", word, "ISEL.bits"), "scenario()") == expected


def test_wrcr_that_sets_uctl_v_takes_a_valid_candidate_bank(shared_tree: Any) -> None:
    tree = shared_tree(["add"])
    scenario = _wrcr("UCTL = Mk_UCTL_value(sail_zeros(64));", "0x010E", "0x0000000100000000", "UCTL.bits")
    assert tree.evaluate(scenario, "scenario()") == "(SINGLE_STEP, 0x0000000100000000)"


@pytest.mark.parametrize(("v", "expected"), [("0x0000000100000000", "INVALID_CONTROL_VALUE"), ("0x0", "SINGLE_STEP")])
def test_wrcr_to_a_user_segment_checks_the_value_only_while_uctl_v_is_one(
    shared_tree: Any, v: str, expected: str
) -> None:
    tree = shared_tree(["add"])
    scenario = _wrcr(
        f"UCTL = Mk_UCTL_value(sail_zero_extend({v}, 64)); UXS = Mk_SEGMENT_value(sail_zeros(64));",
        "0x010D",
        "0x0000000000020002",
        "UXS.bits",
    )
    kept = "0x0000000000000000" if expected == "INVALID_CONTROL_VALUE" else "0x0000000000020002"
    assert tree.evaluate(scenario, "scenario()") == f"({expected}, {kept})"


# Event entry state that WRCR to ECR accepts: EPC can be fetched through ECS, a window over every offset.
_VALID_ENTRY = (
    "ECR = Mk_ECR_value(sail_zeros(64)); EPC = 0x0000000000001000; ECS = Mk_SEGMENT_value(0x0000000000003FFE);"
)


@pytest.mark.parametrize(
    "setup",
    [
        f"FSS = {_RESERVED_SEGMENT};",  # a reserved event-stack segment
        "EPC = 0x0000000000000008;",  # a misaligned EPC
        "ECS = Mk_SEGMENT_value(sail_zeros(64));",  # a disabled ECS, through which EPC cannot be fetched
    ],
)
def test_wrcr_that_sets_ecr_v_rejects_invalid_event_entry_state(shared_tree: Any, setup: str) -> None:
    tree = shared_tree(["add"])
    scenario = _wrcr(f"{_VALID_ENTRY} {setup}", "0x0002", "0x0000000000000001", "ECR.bits")
    assert tree.evaluate(scenario, "scenario()") == "(INVALID_CONTROL_VALUE, 0x0000000000000000)"


def test_wrcr_that_sets_ecr_v_takes_valid_event_entry_state(shared_tree: Any) -> None:
    tree = shared_tree(["add"])
    scenario = _wrcr(_VALID_ENTRY, "0x0002", "0x0000000000000001", "ECR.bits")
    assert tree.evaluate(scenario, "scenario()") == "(SINGLE_STEP, 0x0000000000000001)"


@pytest.mark.parametrize(
    ("kept", "written"),
    [("0x0000000000000080", "0x0000000000000000"), ("0x0000000000000000", "0x0000000000000080")],
)
def test_wrcr_to_ecr_keeps_nmi_p(shared_tree: Any, kept: str, written: str) -> None:
    tree = shared_tree(["add"])
    scenario = _wrcr(f"ECR = Mk_ECR_value({kept});", "0x0002", written, "ECR.bits")
    assert tree.evaluate(scenario, "scenario()") == f"(SINGLE_STEP, {kept})"


def test_an_la45_walk_that_ends_at_an_l2_leaf_maps_its_page(shared_tree: Any) -> None:
    # The Paging example: an L2 leaf with PFN 0x200 maps 0x812345 to 0x812345; the walk sets A in the leaf.
    # The L3 root table is at 1048576 (0x100000); entry 1 of the L2 table at 0x104000 is at 1064968.
    tree = shared_tree(["add"])
    scenario = """
        val scenario : unit -> (bits(64), bits(1))
        function scenario() = {
          pabits = 40;
          STATUS = Mk_STATUS_value(0x0010);
          DS = Mk_SEGMENT_value(0x0000000000003FFE);
          descriptor_write(1048576, 0x000000000010403F);
          descriptor_write(1064968, 0x000000000080000D);
          PTCR = Mk_PTCR_value(0x0000000000100005);
          let _ = emulator_write(64, 0x0000000000812345, 8, 0x0102030405060708);
          let value : bits(64) = read_memory(implicit_location(ref DS, 0x0000000000812345));
          (value, Mk_PAGE_TABLE_LEAF(descriptor_read(1064968))[A])
        }
    """
    assert tree.evaluate(scenario, "scenario()") == "(0x0102030405060708, 0b1)"


@pytest.mark.parametrize(
    ("pointer", "leaf", "result"),
    [
        # U-238: SW in bits 11..10 of both layouts is ignored, and CP is in bits 13..12 of a leaf.
        ("0x0000000000104C3F", "0x0000000000800C0D", "Some(0x0102030405060708)"),
        ("0x000000000010403F", "0x000000000080300D", "Some(0x0102030405060708)"),
        # Bit 9 of a leaf and bit 56 of a table pointer are reserved.
        ("0x000000000010403F", "0x000000000080020D", "None(())"),
        ("0x010000000010403F", "0x000000000080000D", "None(())"),
    ],
)
def test_a_walk_ignores_sw_and_rejects_a_reserved_descriptor_bit(
    shared_tree: Any, pointer: str, leaf: str, result: str
) -> None:
    # The LA45 walk of the Paging example, with the L3 table pointer and the L2 leaf changed.
    tree = shared_tree(["add"])
    scenario = f"""
        val scenario : unit -> option(bits(64))
        function scenario() = {{
          pabits = 40;
          STATUS = Mk_STATUS_value(0x0010);
          DS = Mk_SEGMENT_value(0x0000000000003FFE);
          descriptor_write(1048576, {pointer});
          descriptor_write(1064968, {leaf});
          PTCR = Mk_PTCR_value(0x0000000000100005);
          let _ = emulator_write(64, 0x0000000000812345, 8, 0x0102030405060708);
          try {{ Some(read_memory(implicit_location(ref DS, 0x0000000000812345)) : bits(64)) }}
          catch {{ Event(MALFORMED_PAGE_TABLE_ENTRY, _) => None() }}
        }}
    """
    assert tree.evaluate(scenario, "scenario()") == result


def test_a_store_through_a_disabled_segment_writes_no_byte(shared_tree: Any) -> None:
    # U-236: every access through a disabled segment raises SEGMENT_BOUNDS_VIOLATION before it writes memory.
    tree = shared_tree(["add"])
    scenario = """
        val scenario : unit -> (event, bits(64))
        function scenario() = {
          pabits = 40;
          PTCR = Mk_PTCR_value(sail_zeros(64));
          DS = Mk_SEGMENT_value(0x0000000000000001);
          let _ = emulator_write(64, 0x0000000000000100, 8, 0x0000000000000000);
          let raised : event = try {
            write_memory(implicit_location(ref DS, 0x0000000000000100), 0x1122334455667788);
            SINGLE_STEP
          } catch { Event(found, _) => found };
          (raised, emulator_read(64, 0x0000000000000100, 8))
        }
    """
    assert tree.evaluate(scenario, "scenario()") == "(SEGMENT_BOUNDS_VIOLATION, 0x0000000000000000)"


def test_a_stack_record_that_leaves_the_segment_writes_no_byte(shared_tree: Any) -> None:
    # Access Ranges: a store writes no byte before every byte passes its checks.
    tree = shared_tree(["add"])
    scenario = """
        val scenario : unit -> (event, bits(64), bits(64))
        function scenario() = {
          pabits = 40;
          PTCR = Mk_PTCR_value(sail_zeros(64));
          SS = Mk_SEGMENT_value(0x0000000000011400);
          SP = 0x0000000000004004;
          let _ = emulator_write(64, 0x0000000000013FF4, 8, 0x0000000000000000);
          let raised : event = try {
            write_stack([0x1111111111111111, 0x2222222222222222]);
            SINGLE_STEP
          } catch { Event(found, _) => found };
          (raised, emulator_read(64, 0x0000000000013FF4, 8), SP)
        }
    """
    assert tree.evaluate(scenario, "scenario()") == (
        "(SEGMENT_BOUNDS_VIOLATION, 0x0000000000000000, 0x0000000000004004)"
    )


def test_a_stack_record_read_takes_its_first_slot_from_sp_and_leaves_sp_until_its_release(shared_tree: Any) -> None:
    # Stack Memory: a record read of N bytes occupies SP to SP + N - 1, its first slot at the lowest address; SP holds
    # its value plus N only after the release.
    tree = shared_tree(["add"])
    scenario = """
        val scenario : unit -> (bits(64), bits(64), bits(64), bits(64))
        function scenario() = {
          pabits = 40;
          PTCR = Mk_PTCR_value(sail_zeros(64));
          SS = Mk_SEGMENT_value(0x0000000000003FFE);
          SP = 0x0000000000001000;
          let _ = emulator_write(64, 0x0000000000001000, 8, 0x3333333333333333);
          let _ = emulator_write(64, 0x0000000000001008, 8, 0x2222222222222222);
          let record = read_PAIR();
          let before = SP;
          release_PAIR();
          (record.SECOND, record.FIRST, before, SP)
        }
    """
    assert tree.evaluate(scenario, "scenario()") == (
        "(0x3333333333333333, 0x2222222222222222, 0x0000000000001000, 0x0000000000001010)"
    )


def test_a_near_return_record_read_after_its_write_gives_its_pc_and_sp_before_the_write(shared_tree: Any) -> None:
    # generated-declarations: the read and the release of a record undo its write.
    tree = shared_tree(["add"])
    scenario = """
        val scenario : unit -> (bits(64), bits(64))
        function scenario() = {
          pabits = 40;
          PTCR = Mk_PTCR_value(sail_zeros(64));
          SS = Mk_SEGMENT_value(0x0000000000003FFE);
          SP = 0x0000000000008000;
          write_NEAR_RETURN(struct { PC = 0x0000000000004005 });
          let record = read_NEAR_RETURN();
          release_NEAR_RETURN();
          (record.PC, SP)
        }
    """
    assert tree.evaluate(scenario, "scenario()") == "(0x0000000000004005, 0x0000000000008000)"


def test_a_register_pair_operand_holds_its_first_register_in_the_low_half(shared_tree: Any) -> None:
    # generated-declarations: a pair's value is the second register above the first; a write gives both registers.
    tree = shared_tree(["ldp"])
    scenario = """
        val scenario : unit -> (bits(64), bits(64), bits(128))
        function scenario() = {
          let pair : operand(128) = GENERAL_PAIR((ref R2, ref R3));
          write(pair, 0x3333333333333333_2222222222222222);
          (R2, R3, read(pair))
        }
    """
    assert tree.evaluate(scenario, "scenario()") == (
        "(0x2222222222222222, 0x3333333333333333, 0x33333333333333332222222222222222)"
    )


def test_a_stack_record_read_that_leaves_the_segment_changes_no_sp(shared_tree: Any) -> None:
    # Stack Memory: a fault before the commit changes none of the registers.
    tree = shared_tree(["add"])
    scenario = """
        val scenario : unit -> (event, bits(64))
        function scenario() = {
          pabits = 40;
          PTCR = Mk_PTCR_value(sail_zeros(64));
          SS = Mk_SEGMENT_value(0x0000000000011400);
          SP = 0x0000000000003FFC;
          let raised : event = try { let _ = read_NEAR_RETURN(); SINGLE_STEP } catch { Event(found, _) => found };
          (raised, SP)
        }
    """
    assert tree.evaluate(scenario, "scenario()") == "(SEGMENT_BOUNDS_VIOLATION, 0x0000000000003FFC)"


def test_cmpxchg_writes_z_and_clears_n_c_and_v(shared_tree: Any) -> None:
    # U-119: CMPXCHG declares Z computed and N, C and V zero; equal values store desired.
    tree = shared_tree(["cmpxchg"])
    scenario = """
        val scenario : unit -> (bits(16), bits(64), bits(64))
        function scenario() = {
          pabits = 40;
          PTCR = Mk_PTCR_value(sail_zeros(64));
          DS = Mk_SEGMENT_value(0x0000000000003FFE);
          FLAGS = Mk_FLAGS_value(0x0007);
          R1 = 0x0000000000000005;
          R2 = 0x0000000000000009;
          let _ = emulator_write(64, 0x0000000000002000, 8, 0x0000000000000005);
          CMPXCHG(64, MEMORY_ORDER_SEQCST, GENERAL(ref R1), GENERAL(ref R2),
                  implicit_location(ref DS, 0x0000000000002000));
          (FLAGS.bits, emulator_read(64, 0x0000000000002000, 8), R1)
        }
    """
    assert tree.evaluate(scenario, "scenario()") == "(0x0008, 0x0000000000000009, 0x0000000000000005)"


@pytest.mark.parametrize(
    ("size", "dst", "src", "carry", "expected"),
    [
        # 0x7F + 0x00 + C 1 = 0x80: N and V set; the register write zero-extends the B result.
        (8, "0xFFFFFFFFFFFFFF7F", "0x0000000000000000", "0x0002", "(0x0000000000000080, 0x0005)"),
        # 0xFFFFFFFF + 0 + C 1 = 2^32: the result value is 0, Z and C set.
        (32, "0x00000000FFFFFFFF", "0x0000000000000000", "0x0002", "(0x0000000000000000, 0x000A)"),
        # Without an incoming carry, 0x7F + 0x00 is 0x7F and writes Z, N, C and V as 0.
        (8, "0x000000000000007F", "0x0000000000000000", "0x000D", "(0x000000000000007F, 0x0000)"),
    ],
)
def test_adc_adds_the_incoming_carry_and_writes_the_flags_of_the_sum(
    shared_tree: Any, size: int, dst: str, src: str, carry: str, expected: str
) -> None:
    tree = shared_tree(["adc"])
    scenario = f"""
        val scenario : unit -> (bits(64), bits(16))
        function scenario() = {{
          FLAGS = Mk_FLAGS_value({carry});
          R1 = {src};
          R2 = {dst};
          ADC({size}, GENERAL(ref R1), GENERAL(ref R2));
          (R2, FLAGS.bits)
        }}
    """
    assert tree.evaluate(scenario, "scenario()") == expected


@pytest.mark.parametrize(
    ("dividend", "divisor", "expected"),
    [
        # B -7 / 2: the quotient -3 is truncated toward zero, the remainder -1 has the sign of the dividend, and both
        # are sign-extended to 64 bits.
        ("0x00000000000000F9", "0x0000000000000002", "(SINGLE_STEP, 0xFFFFFFFFFFFFFFFD, 0xFFFFFFFFFFFFFFFF)"),
        # A zero divisor and the most negative B value divided by -1 change no destination.
        ("0x00000000000000F9", "0x0000000000000000", "(DIVIDE_BY_ZERO, 0x00000000000000F9, 0x1111111111111111)"),
        (
            "0x0000000000000080",
            "0x00000000000000FF",
            "(SIGNED_DIVIDE_OVERFLOW, 0x0000000000000080, 0x1111111111111111)",
        ),
    ],
)
def test_divmods_writes_the_truncated_quotient_and_the_remainder(
    shared_tree: Any, dividend: str, divisor: str, expected: str
) -> None:
    tree = shared_tree(["divmods"])
    scenario = f"""
        val scenario : unit -> (event, bits(64), bits(64))
        function scenario() = {{
          R1 = {divisor};
          R2 = {dividend};
          R3 = 0x1111111111111111;
          let raised : event = try {{
            DIVMODS(8, GENERAL(ref R1), GENERAL(ref R2), GENERAL(ref R3));
            SINGLE_STEP
          }} catch {{ Event(found, _) => found }};
          (raised, R2, R3)
        }}
    """
    assert tree.evaluate(scenario, "scenario()") == expected


def test_bfextu_writes_the_zero_extended_bit_field(shared_tree: Any) -> None:
    # Bit Fields: lsb 4 and width 7 encode the bit field of position 4 and width 8; in the W value 0xABCD it is 0xBC.
    tree = shared_tree(["bfextu"])
    scenario = """
        val scenario : unit -> bits(64)
        function scenario() = {
          R1 = 0x000000000000ABCD;
          R2 = 0xFFFFFFFFFFFFFFFF;
          BFEXTU(16, Immediate(0x0004), Immediate(0x0007), GENERAL(ref R1), GENERAL(ref R2));
          R2
        }
    """
    assert tree.evaluate(scenario, "scenario()") == "0x00000000000000BC"


@pytest.mark.parametrize(
    ("offset", "expected"),
    [
        # Register Pairs: bits 63..0 go to the even register, bits 127..64 to the odd one.
        ("0x0000000000002000", "(SINGLE_STEP, 0x1111111111111111, 0x2222222222222222)"),
        # LDP loads a naturally aligned 16-byte value; a misaligned one changes neither register.
        ("0x0000000000002008", "(ALIGNMENT_FAULT, 0x0000000000000000, 0x0000000000000000)"),
    ],
)
def test_ldp_loads_an_aligned_16_byte_value_into_the_pair(shared_tree: Any, offset: str, expected: str) -> None:
    tree = shared_tree(["ldp"])
    scenario = f"""
        val scenario : unit -> (event, bits(64), bits(64))
        function scenario() = {{
          pabits = 40;
          PTCR = Mk_PTCR_value(sail_zeros(64));
          DS = Mk_SEGMENT_value(0x0000000000003FFE);
          R2 = sail_zeros(64);
          R3 = sail_zeros(64);
          let _ = emulator_write(64, 0x0000000000002000, 8, 0x1111111111111111);
          let _ = emulator_write(64, 0x0000000000002008, 8, 0x2222222222222222);
          let raised : event = try {{
            LDP(implicit_location(ref DS, {offset}), GENERAL_PAIR((ref R2, ref R3)));
            SINGLE_STEP
          }} catch {{ Event(found, _) => found }};
          (raised, R2, R3)
        }}
    """
    assert tree.evaluate(scenario, "scenario()") == expected


def test_a_misaligned_atomic_operand_raises_alignment_fault_and_writes_no_memory(shared_tree: Any) -> None:
    # Alignment: the memory operand of an atomic read-modify-write instruction must be naturally aligned.
    tree = shared_tree(["cmpxchg"])
    scenario = """
        val scenario : unit -> (event, bits(64))
        function scenario() = {
          pabits = 40;
          PTCR = Mk_PTCR_value(sail_zeros(64));
          DS = Mk_SEGMENT_value(0x0000000000003FFE);
          R1 = 0x0000000000000005;
          R2 = 0x0000000000000009;
          let _ = emulator_write(64, 0x0000000000002004, 8, 0x0000000000000005);
          let raised : event = try {
            CMPXCHG(64, MEMORY_ORDER_SEQCST, GENERAL(ref R1), GENERAL(ref R2),
                    implicit_location(ref DS, 0x0000000000002004));
            SINGLE_STEP
          } catch { Event(found, _) => found };
          (raised, emulator_read(64, 0x0000000000002004, 8))
        }
    """
    assert tree.evaluate(scenario, "scenario()") == "(ALIGNMENT_FAULT, 0x0000000000000005)"


@pytest.mark.parametrize(
    ("leaf", "expected"),
    [
        # sail-operation: the old memory value goes to value, and memory holds the sum.
        ("0x000000000080000D", "(SINGLE_STEP, 0x0000000000000008, 0x0000000000000005)"),
        # A read-only page fails the checks of the atomic read; neither memory nor value changes.
        ("0x0000000000800001", "(PAGE_PERMISSION_VIOLATION, 0x0000000000000005, 0x0000000000000003)"),
    ],
)
def test_fetchadd_returns_the_old_value_and_stores_the_sum(shared_tree: Any, leaf: str, expected: str) -> None:
    # The LA45 mapping of the Paging example: an L2 leaf with PFN 0x200 maps 0x812340 to 0x812340.
    tree = shared_tree(["fetchadd"])
    scenario = f"""
        val scenario : unit -> (event, bits(64), bits(64))
        function scenario() = {{
          pabits = 40;
          STATUS = Mk_STATUS_value(0x0010);
          DS = Mk_SEGMENT_value(0x0000000000003FFE);
          descriptor_write(1048576, 0x000000000010403F);
          descriptor_write(1064968, {leaf});
          PTCR = Mk_PTCR_value(0x0000000000100005);
          let _ = emulator_write(64, 0x0000000000812340, 8, 0x0000000000000005);
          R1 = 0x0000000000000003;
          let raised : event = try {{
            let memory : address = implicit_location(ref DS, 0x0000000000812340);
            FETCHADD(64, MEMORY_ORDER_SEQCST, GENERAL(ref R1), memory);
            SINGLE_STEP
          }} catch {{ Event(found, _) => found }};
          (raised, emulator_read(64, 0x0000000000812340, 8), R1)
        }}
    """
    assert tree.evaluate(scenario, "scenario()") == expected


_LINK_STATE = """
          pabits = 40;
          PTCR = Mk_PTCR_value(sail_zeros(64));
          SS = Mk_SEGMENT_value(0x0000000000003FFE);
          LKH = sail_zeros(64);
          LKL = sail_zeros(64);
          LANDING_PENDING = 0b0;
          SP = 0x0000000000008000;
          PC = 0x0000000000003000;
          instruction_bytes = 3;
"""


@pytest.mark.parametrize(
    ("link", "expected"),
    [
        # LPA.A one and PA zero: RET writes LPC to PC, adds 8 to SP and clears LPC and LPA.
        ("0x8000000000000000", "(0x0000000000004005, 0x0000000000008008, 0x0000000000000000, 0x0000000000000000)"),
        # PA not zero: RET adds 16 to SP and does not authenticate PA.
        ("0x8000000000000001", "(0x0000000000004005, 0x0000000000008010, 0x0000000000000000, 0x0000000000000000)"),
        # LPA.A zero: RET reads the near return record and keeps LPC and LPA.
        ("0x0000000000000000", "(0x0000000000005005, 0x0000000000008008, 0x0000000000004005, 0x0000000000000000)"),
    ],
)
def test_ret_takes_the_resident_continuation_or_the_near_return_record(
    shared_tree: Any, link: str, expected: str
) -> None:
    tree = shared_tree(["ret"])
    scenario = f"""
        val scenario : unit -> (bits(64), bits(64), bits(64), bits(64))
        function scenario() = {{
          {_LINK_STATE}
          LPC = 0x0000000000004005;
          LPA = Mk_LPA_value({link});
          let _ = emulator_write(64, 0x0000000000008000, 8, 0x0000000000005005);
          RET();
          (next_pc, SP, LPC, LPA.bits)
        }}
    """
    assert tree.evaluate(scenario, "scenario()") == expected


def test_fcall_installs_the_following_instruction_and_ret_returns_to_it(shared_tree: Any) -> None:
    # FCALL +0x10 at 0x3000, three bytes long: it decrements SP by 8, sets LPC to 0x3003 with A one and PA zero, and
    # moves to 0x3010; RET there returns to 0x3003 and restores SP.
    tree = shared_tree(["fcall", "ret"])
    scenario = f"""
        val scenario : unit -> (bits(64), bits(64), bits(64), bits(64), bits(64))
        function scenario() = {{
          {_LINK_STATE}
          LPA = Mk_LPA_value(sail_zeros(64));
          FCALL(Relative(0x0000000000000010));
          let (called, stacked, installed) = (next_pc, SP, LPA.bits);
          PC = next_pc;
          RET();
          (called, stacked, installed, next_pc, SP)
        }}
    """
    assert tree.evaluate(scenario, "scenario()") == (
        "(0x0000000000003010, 0x0000000000007FF8, 0x8000000000000000, 0x0000000000003003, 0x0000000000008000)"
    )


def test_fcall_with_a_live_resident_continuation_raises_invalid_control_transition(shared_tree: Any) -> None:
    tree = shared_tree(["fcall"])
    scenario = f"""
        val scenario : unit -> (event, bits(64))
        function scenario() = {{
          {_LINK_STATE}
          LPC = 0x0000000000004005;
          LPA = Mk_LPA_value(0x8000000000000000);
          let raised : event = try {{ FCALL(Relative(0x0000000000000010)); SINGLE_STEP }} catch {{ Event(e, _) => e }};
          (raised, LPC)
        }}
    """
    assert tree.evaluate(scenario, "scenario()") == "(INVALID_CONTROL_TRANSITION, 0x0000000000004005)"


_GENERAL = "R1 = 0x0000000000000011; R2 = 0x0000000000000022; R3 = 0x0000000000000033;"
_FLOAT = ALL_EXTENSIONS + " F1 = 0x0000000000000011; F2 = 0x0000000000000022; F3 = 0x0000000000000033;"
_DECODES = {
    # ADD.Q R1, R2: the short form; z selects Q in SIZE_LQ.
    "add": (
        _GENERAL,
        instruction_record("10", "00001100010010"),
        "ADD_FORM1(o) => o.size == 64 & *(o.src) == R1 & *(o.dst) == R2",
    ),
    # JEQ with the 8-bit displacement -2.
    "jcc": (
        "",
        instruction_record("10", "11001011111110"),
        "Jcc_FORM0(o) => o.cc == CONDITION_CODE_EQ & o.target == 0xFFFFFFFFFFFFFFFE",
    ),
    # CALL with the 16-bit displacement 0x10: 3 + L bytes with L = 2.
    "call": (
        "",
        instruction_record("110010", "111011110000000010", bytes([0x10, 0x00])),
        "CALL_FORM0(o) => o.target == 0x0000000000000010",
    ),
    # CMPXCHG.Q/ACQUIRE R1, R2, [R3]: the EA field selects the GPR form with base R3.
    "cmpxchg": (
        _GENERAL + " DS = Mk_SEGMENT_value(0x0000000000000005);",
        instruction_record("110010", "1111110001010011001000100100000011"),
        "CMPXCHG_FORM0(o) => o.size == 64 & o.order == MEMORY_ORDER_ACQUIRE & *(o.expected) == R1"
        " & *(o.desired) == R2 & o.memory.form == EA_GPR & (*(o.memory.segment)).bits == DS.bits"
        " & (match o.memory.base { Some(r) => *r == R3, None() => false })",
    ),
    # WRCR R1, 0x0300.
    "wrcr": (
        _GENERAL,
        instruction_record("110010", "111011010100010001", bytes([0x00, 0x03])),
        "WRCR_FORM0(o) => *(o.src) == R1 & o.dst == 0x0300",
    ),
    # FADD.D F1, F2.
    "fadd": (
        _FLOAT,
        instruction_record("110000", "101000101000010010"),
        "FADD_FORM0(o) => o.size == 64 & *(o.src) == F1 & *(o.dst) == F2",
    ),
    # FMADD.S F1, F2, F3.
    "fmadd": (
        _FLOAT,
        instruction_record("110001", "11111001100101000100100011"),
        "FMADD_FORM0(o) => o.size == 32 & *(o.lhs) == F1 & *(o.rhs) == F2 & *(o.dst) == F3",
    ),
    # VZIPLO.Q P1, V2, V3.
    "vziplo": (
        ALL_EXTENSIONS + " P1 = sail_ones(sizeof(PREDICATE_width)); V2 = sail_ones(sizeof(VECTOR_width));",
        instruction_record("110010", "1111110111101011111000010001000011"),
        "VZIPLO_FORM0(o) => o.size == 64 & *(o.govern) == P1 & *(o.src) == V2 & *(o.dst) == V3",
    ),
}


@pytest.mark.parametrize("member", sorted(_DECODES))
def test_decode_gives_the_form_and_the_operands_of_an_encoding(shared_tree: Any, member: str) -> None:
    # U-012: the decode of each representative encoding, generated from the encoding declarations.
    setup, record, arm = _DECODES[member]
    tree = shared_tree([member])
    scenario = f"""
        val scenario : unit -> bool
        function scenario() = {{
          {setup}
          match decode({record}) {{ {arm}, _ => false }}
        }}
    """
    assert tree.evaluate(scenario, "scenario()") == "true"


def test_a_system_call_from_user_mode_saves_the_user_context_bank(shared_tree: Any) -> None:
    # The System Calls example: the entry writes UPC and UINFO, loads SSP and starts at EPC; ERET continues the program.
    tree = shared_tree(["syscall"])
    scenario = (
        ENTRY_STATE
        + """
        val scenario : unit -> bool
        function scenario() = {
          ready();
          STATUS = Mk_STATUS_value(0x0000);
          PC = 0x0000000000400010;
          SP = 0x0000000000007000;
          let addresses : exception_addresses = struct {
            instruction = 0x0000000000400010, following = 0x0000000000400011, source = sail_zeros(64)
          };
          deliver(exception_delivery(SYSTEM_CALL, addresses, no_payload));
          let entered = UPC == 0x0000000000400011 & UINFO.bits == 0x0000000000000003 & USP == 0x0000000000007000
            & SP == 0x0000000000080000 & next_pc == 0x0000000000001000 & STATUS[EDEPTH] == 0x1 & STATUS[UO] == 0b1
            & STATUS[PM] == 0b1 & UCTL[V] == 0b1;
          let _ = event_return();
          entered & next_pc == 0x0000000000400011 & SP == 0x0000000000007000 & STATUS.bits == 0x0000 & UCTL[V] == 0b0
        }
    """
    )
    assert tree.evaluate(scenario, "scenario()") == "true"


def test_a_nested_entry_stores_a_frame_below_sp(shared_tree: Any) -> None:
    # The nested example: a PAGE frame of 96 bytes below SP, EDEPTH 2 and UO kept; ERET restores the handler.
    tree = shared_tree(["syscall"])
    scenario = (
        ENTRY_STATE
        + """
        val scenario : unit -> bool
        function scenario() = {
          ready();
          STATUS = [Mk_STATUS_value(0x0000) with PM = 0b1, EA = 0b1, EDEPTH = 0x1, UO = 0b1];
          PC = 0x0000000000002000;
          SP = 0x0000000000088000;
          let addresses : exception_addresses = struct {
            instruction = 0x0000000000002000, following = 0x0000000000002004, source = sail_zeros(64)
          };
          deliver(exception_delivery(PAGE_NOT_PRESENT, addresses, no_payload));
          let location : address = implicit_location(ref SS, SP);
          let control = Mk_FRAME_FRAME_CONTROL(read_memory(location));
          let entered = SP == 0x0000000000087FA0 & STATUS[EDEPTH] == 0x2 & STATUS[UO] == 0b1
            & control[FRAME_SIZE] == 0x0C & control[FRAME_TYPE] == 0x2;
          let _ = event_return();
          entered & next_pc == 0x0000000000002000 & SP == 0x0000000000088000 & STATUS[EDEPTH] == 0x1
        }
    """
    )
    assert tree.evaluate(scenario, "scenario()") == "true"


def test_an_entry_that_fails_its_checks_twice_shuts_down(shared_tree: Any) -> None:
    # Delivery Failure and Shutdown: a misaligned EPC fails the entry and the delivery-failure entry; no state changes.
    tree = shared_tree(["syscall"])
    scenario = (
        ENTRY_STATE
        + """
        val scenario : unit -> bool
        function scenario() = {
          ready();
          EPC = 0x0000000000001004;
          STATUS = Mk_STATUS_value(0x0000);
          PC = 0x0000000000400010;
          let addresses : exception_addresses = struct {
            instruction = 0x0000000000400010, following = 0x0000000000400011, source = sail_zeros(64)
          };
          deliver(exception_delivery(SYSTEM_CALL, addresses, no_payload));
          shutdown & PC == 0x0000000000400010 & STATUS.bits == 0x0000 & UCTL[V] == 0b0
        }
    """
    )
    assert tree.evaluate(scenario, "scenario()") == "true"


def test_a_user_origin_entry_exchanges_xs_through_uxs(shared_tree: Any) -> None:
    # context-segment: a user-origin entry saves XS in UXS and loads EXS; the U-bank return restores XS from UXS.
    tree = shared_tree(["syscall"])
    scenario = (
        ENTRY_STATE
        + """
        val scenario : unit -> bool
        function scenario() = {
          ready();
          EXS = Mk_SEGMENT_value(0x0000000000013FFE);
          XS = Mk_SEGMENT_value(0x0000000000011400);
          STATUS = Mk_STATUS_value(0x0000);
          PC = 0x0000000000400010;
          SP = 0x0000000000007000;
          let addresses : exception_addresses = struct {
            instruction = 0x0000000000400010, following = 0x0000000000400011, source = sail_zeros(64)
          };
          deliver(exception_delivery(SYSTEM_CALL, addresses, no_payload));
          let entered = UXS.bits == 0x0000000000011400 & XS.bits == 0x0000000000013FFE;
          let _ = event_return();
          entered & XS.bits == 0x0000000000011400
        }
    """
    )
    assert tree.evaluate(scenario, "scenario()") == "true"


def test_a_nested_entry_saves_xs_in_its_frame(shared_tree: Any) -> None:
    # context-segment: a supervisor-origin entry stores XS in SAVED_XS at +0x38 and loads EXS; ERET restores XS.
    tree = shared_tree(["syscall"])
    scenario = (
        ENTRY_STATE
        + """
        val scenario : unit -> bool
        function scenario() = {
          ready();
          EXS = Mk_SEGMENT_value(0x0000000000013FFE);
          XS = Mk_SEGMENT_value(0x0000000000011400);
          STATUS = [Mk_STATUS_value(0x0000) with PM = 0b1, EA = 0b1, EDEPTH = 0x1, UO = 0b1];
          PC = 0x0000000000002000;
          SP = 0x0000000000088000;
          let addresses : exception_addresses = struct {
            instruction = 0x0000000000002000, following = 0x0000000000002004, source = sail_zeros(64)
          };
          deliver(exception_delivery(PAGE_NOT_PRESENT, addresses, no_payload));
          let saved : bits(64) = read_memory(implicit_location(ref SS, SP + 0x0000000000000038));
          let entered = saved == 0x0000000000011400 & XS.bits == 0x0000000000013FFE;
          let _ = event_return();
          entered & XS.bits == 0x0000000000011400
        }
    """
    )
    assert tree.evaluate(scenario, "scenario()") == "true"


def test_a_stacked_return_to_user_mode_checks_the_user_status(shared_tree: Any) -> None:
    # The entry from STATUS PM 0, EA 1, EDEPTH 1, UO 1 saves that STATUS in a frame. Its saved EDEPTH and UO match,
    # but a user STATUS has EA, EDEPTH and UO clear, so the stacked return rejects it.
    tree = shared_tree(["syscall"])
    scenario = (
        ENTRY_STATE
        + """
        val scenario : unit -> (event, bits(16))
        function scenario() = {
          ready();
          STATUS = [Mk_STATUS_value(0x0000) with EA = 0b1, EDEPTH = 0x1, UO = 0b1];
          PC = 0x0000000000002000;
          SP = 0x0000000000088000;
          let addresses : exception_addresses = struct {
            instruction = 0x0000000000002000, following = 0x0000000000002004, source = sail_zeros(64)
          };
          deliver(exception_delivery(PAGE_NOT_PRESENT, addresses, no_payload));
          let raised : event = try { let _ = event_return(); SINGLE_STEP } catch { Event(found, _) => found };
          (raised, STATUS.bits)
        }
    """
    )
    assert tree.evaluate(scenario, "scenario()") == "(INVALID_CONTROL_TRANSITION, 0x0491)"


def test_a_stacked_return_rejects_a_reserved_saved_xs(shared_tree: Any) -> None:
    tree = shared_tree(["syscall"])
    scenario = (
        ENTRY_STATE
        + """
        val scenario : unit -> event
        function scenario() = {
          ready();
          STATUS = [Mk_STATUS_value(0x0000) with PM = 0b1, EA = 0b1, EDEPTH = 0x1, UO = 0b1];
          PC = 0x0000000000002000;
          SP = 0x0000000000088000;
          let addresses : exception_addresses = struct {
            instruction = 0x0000000000002000, following = 0x0000000000002004, source = sail_zeros(64)
          };
          deliver(exception_delivery(PAGE_NOT_PRESENT, addresses, no_payload));
          write_memory(implicit_location(ref SS, SP + 0x0000000000000038), 0x0000000000020002);
          try { let _ = event_return(); SINGLE_STEP } catch { Event(raised, _) => raised }
        }
    """
    )
    assert tree.evaluate(scenario, "scenario()") == "INVALID_CONTROL_TRANSITION"


def test_an_entry_with_a_reserved_exs_fails_and_changes_nothing(shared_tree: Any) -> None:
    # The entry check covers EXS; its delivery-failure entry fails the same check, so the processor shuts down.
    tree = shared_tree(["syscall"])
    scenario = (
        ENTRY_STATE
        + """
        val scenario : unit -> bool
        function scenario() = {
          ready();
          EXS = Mk_SEGMENT_value(0x0000000000020002);
          XS = Mk_SEGMENT_value(0x0000000000011400);
          STATUS = Mk_STATUS_value(0x0000);
          PC = 0x0000000000400010;
          let addresses : exception_addresses = struct {
            instruction = 0x0000000000400010, following = 0x0000000000400011, source = sail_zeros(64)
          };
          deliver(exception_delivery(SYSTEM_CALL, addresses, no_payload));
          shutdown & XS.bits == 0x0000000000011400 & UCTL[V] == 0b0
        }
    """
    )
    assert tree.evaluate(scenario, "scenario()") == "true"


def test_a_nested_entry_saves_landing_pending_in_its_frame(shared_tree: Any) -> None:
    # cfi/landing-check: the entry saves LANDING_PENDING in FRAME_CONTROL and clears it; ERET restores it, so the first
    # fetch after the return makes the landing check.
    tree = shared_tree(["syscall"])
    scenario = (
        ENTRY_STATE
        + """
        val scenario : unit -> bool
        function scenario() = {
          ready();
          STATUS = [Mk_STATUS_value(0x0000) with PM = 0b1, EA = 0b1, EDEPTH = 0x1, UO = 0b1];
          PC = 0x0000000000002000;
          SP = 0x0000000000088000;
          LANDING_PENDING = 0b1;
          let addresses : exception_addresses = struct {
            instruction = 0x0000000000002000, following = 0x0000000000002004, source = sail_zeros(64)
          };
          deliver(exception_delivery(PAGE_NOT_PRESENT, addresses, no_payload));
          let location : address = implicit_location(ref SS, SP);
          let control = Mk_FRAME_FRAME_CONTROL(read_memory(location));
          let entered = LANDING_PENDING == 0b0 & control[SAVED_LANDING_PENDING] == 0b1;
          let _ = event_return();
          entered & LANDING_PENDING == 0b1
        }
    """
    )
    assert tree.evaluate(scenario, "scenario()") == "true"


def test_a_user_origin_entry_saves_landing_pending_in_uinfo(shared_tree: Any) -> None:
    # cfi/landing-check: from user mode the entry saves LANDING_PENDING in UINFO; the U-bank return restores it.
    tree = shared_tree(["syscall"])
    scenario = (
        ENTRY_STATE
        + """
        val scenario : unit -> bool
        function scenario() = {
          ready();
          STATUS = Mk_STATUS_value(0x0000);
          PC = 0x0000000000400010;
          SP = 0x0000000000007000;
          LANDING_PENDING = 0b1;
          let addresses : exception_addresses = struct {
            instruction = 0x0000000000400010, following = 0x0000000000400011, source = sail_zeros(64)
          };
          deliver(exception_delivery(SYSTEM_CALL, addresses, no_payload));
          let entered = LANDING_PENDING == 0b0 & UINFO[SAVED_LANDING_PENDING] == 0b1;
          let _ = event_return();
          entered & LANDING_PENDING == 0b1
        }
    """
    )
    assert tree.evaluate(scenario, "scenario()") == "true"


def test_a_write_of_an_f_register_sets_fp_state_modified(shared_tree: Any) -> None:
    # sail-model/generated-declarations: the write that FADD makes to an F register sets FP_STATE_MODIFIED.
    tree = shared_tree(["fadd"])
    scenario = """
        val scenario : unit -> bits(1)
        function scenario() = {
          FP_STATE_MODIFIED = 0b0;
          FSTATUS = Mk_FSTATUS_value(0x0000);
          F1 = 0x000000003F800000;
          F2 = 0x0000000040000000;
          FADD(32, FLOAT(ref F1), FLOAT(ref F2));
          FP_STATE_MODIFIED
        }
    """
    assert tree.evaluate(scenario, "scenario()") == "0b1"


def test_a_register_jcc_sets_landing_pending_while_the_key_is_nonzero(shared_tree: Any) -> None:
    # cfi/landing-check: a taken register-form Jcc is an indirect control transfer.
    tree = shared_tree(["jcc", "cfiland"])
    scenario = """
        val scenario : unit -> (bits(64), bits(1))
        function scenario() = {
          LKH = sail_zeros(64);
          LKL = 0x0000000000000001;
          LANDING_PENDING = 0b0;
          FLAGS = Mk_FLAGS_value(0x0008);
          R1 = 0x0000000000004000;
          Jcc(64, CONDITION_CODE_EQ, GENERAL(ref R1));
          (next_pc, LANDING_PENDING)
        }
    """
    assert tree.evaluate(scenario, "scenario()") == "(0x0000000000004000, 0b1)"


@pytest.mark.parametrize(
    ("key", "flags", "target"),
    [
        ("0x0000000000000001", "0x0008", "Relative(0x0000000000000010)"),
        ("0x0000000000000001", "0x0000", "GENERAL(ref R1)"),
        ("0x0000000000000000", "0x0008", "GENERAL(ref R1)"),
    ],
    ids=["direct", "condition false", "key zero"],
)
def test_other_control_transfers_keep_landing_pending(shared_tree: Any, key: str, flags: str, target: str) -> None:
    # cfi/landing-check: a direct transfer, a transfer whose condition is false and a transfer while the key is zero do
    # not change LANDING_PENDING.
    tree = shared_tree(["jcc", "cfiland"])
    scenario = f"""
        val scenario : unit -> bits(1)
        function scenario() = {{
          LKH = sail_zeros(64);
          LKL = {key};
          LANDING_PENDING = 0b0;
          FLAGS = Mk_FLAGS_value({flags});
          PC = 0x0000000000001000;
          R1 = 0x0000000000004000;
          Jcc(64, CONDITION_CODE_EQ, {target});
          LANDING_PENDING
        }}
    """
    assert tree.evaluate(scenario, "scenario()") == "0b0"


def test_a_landing_on_an_instruction_other_than_cfiland_raises_indirect_landing_violation(shared_tree: Any) -> None:
    # cfi/landing-check: with LANDING_PENDING 1, the fetch of ADD.Q R1, R2 raises the violation and clears the bit.
    tree = shared_tree(["add", "cfiland"])
    scenario = (
        FETCH_STATE
        + """
        val scenario : unit -> (event, bits(1))
        function scenario() = {
          fetch_ready();
          let _ = emulator_write(64, 0x0000000000003000, 2, 0x1283);
          PC = 0x0000000000003000;
          LANDING_PENDING = 0b1;
          let raised : event = try { let _ = fetch_instruction(); SINGLE_STEP } catch { Event(e, _) => e };
          (raised, LANDING_PENDING)
        }
    """
    )
    assert tree.evaluate(scenario, "scenario()") == "(INDIRECT_LANDING_VIOLATION, 0b0)"


def test_the_landing_check_comes_before_the_decode_checks(shared_tree: Any) -> None:
    # cfi/landing-check: byte 0xFC has the length field 15, which no encoding has. The fetch read the byte, so the
    # landing check comes before the INVALID_OPCODE of the decode.
    tree = shared_tree(["add", "cfiland"])
    scenario = (
        FETCH_STATE
        + """
        val scenario : unit -> (event, bits(1))
        function scenario() = {
          fetch_ready();
          let _ = emulator_write(64, 0x0000000000003000, 1, 0xFC);
          PC = 0x0000000000003000;
          LANDING_PENDING = 0b1;
          let raised : event = try { let _ = fetch_instruction(); SINGLE_STEP } catch { Event(e, _) => e };
          (raised, LANDING_PENDING)
        }
    """
    )
    assert tree.evaluate(scenario, "scenario()") == "(INDIRECT_LANDING_VIOLATION, 0b0)"


def test_a_landing_on_bkpt_passes_the_landing_check(shared_tree: Any) -> None:
    # cfi/landing-check (U-262): the fetch of BKPT passes the landing check and clears LANDING_PENDING; BKPT then raises
    # EXPLICIT_BREAKPOINT as it always does.
    tree = shared_tree(["bkpt", "cfiland"])
    scenario = (
        FETCH_STATE
        + """
        val scenario : unit -> bool
        function scenario() = {
          fetch_ready();
          let _ = emulator_write(64, 0x0000000000003000, 1, 0x07);
          PC = 0x0000000000003000;
          LANDING_PENDING = 0b1;
          match fetch_instruction() { BKPT_FORM0() => LANDING_PENDING == 0b0, _ => false }
        }
    """
    )
    assert tree.evaluate(scenario, "scenario()") == "true"


def test_a_landing_on_cfiland_clears_landing_pending(shared_tree: Any) -> None:
    # cfi/landing-check: the fetch of CFILAND passes the landing check.
    tree = shared_tree(["add", "cfiland"])
    scenario = (
        FETCH_STATE
        + """
        val scenario : unit -> bool
        function scenario() = {
          fetch_ready();
          let _ = emulator_write(64, 0x0000000000003000, 1, 0x06);
          PC = 0x0000000000003000;
          LANDING_PENDING = 0b1;
          match fetch_instruction() { CFILAND_FORM0() => LANDING_PENDING == 0b0, _ => false }
        }
    """
    )
    assert tree.evaluate(scenario, "scenario()") == "true"


def test_the_first_fetch_after_eret_makes_the_landing_check(shared_tree: Any) -> None:
    # cfi/landing-check: an event before the landing check saves LANDING_PENDING; after ERET the fetch at the
    # returned PC makes the check.
    tree = shared_tree(["add", "cfiland", "syscall"])
    scenario = (
        ENTRY_STATE
        + """
        val scenario : unit -> event
        function scenario() = {
          ready();
          CS = Mk_SEGMENT_value(0x0000000000003FFE);
          STATUS = [Mk_STATUS_value(0x0000) with PM = 0b1, EA = 0b1, EDEPTH = 0x1, UO = 0b1];
          let _ = emulator_write(64, 0x0000000000002000, 2, 0x1283);
          PC = 0x0000000000002000;
          SP = 0x0000000000088000;
          LANDING_PENDING = 0b1;
          let addresses : exception_addresses = struct {
            instruction = 0x0000000000002000, following = 0x0000000000002002, source = sail_zeros(64)
          };
          deliver(exception_delivery(PAGE_NOT_PRESENT, addresses, no_payload));
          let _ = event_return();
          try { let _ = fetch_instruction(); SINGLE_STEP } catch { Event(e, _) => e }
        }
    """
    )
    assert tree.evaluate(scenario, "scenario()") == "INDIRECT_LANDING_VIOLATION"


_WRCR_ITHRESH = encoded("110010", "111011010100010001", bytes([0x01, 0x03]))  # WRCR R1, ITHRESH


@pytest.mark.parametrize(
    ("instruction", "mode", "expected"),
    [
        # privilege-check: a supervisor instruction in user mode raises PRIVILEGE_VIOLATION and changes nothing.
        (_WRCR_ITHRESH, "0b0", "(PRIVILEGE_VIOLATION, 0x0000000000000000)"),
        (_WRCR_ITHRESH, "0b1", "(SINGLE_STEP, 0x0000000000000011)"),
        # The privilege check comes before the operand checks: an unassigned selector in user mode.
        (
            encoded("110010", "111011010100010001", bytes([0xFF, 0x7F])),
            "0b0",
            "(PRIVILEGE_VIOLATION, 0x0000000000000000)",
        ),
    ],
)
def test_the_execution_checks_the_privilege_of_the_instruction(
    shared_tree: Any, instruction: bytes, mode: str, expected: str
) -> None:
    tree = shared_tree(["wrcr"])
    setup = "ITHRESH = Mk_ITHRESH_value(sail_zeros(64)); R1 = 0x0000000000000011;"
    assert tree.evaluate(execute_in_mode(instruction, mode, setup, "ITHRESH.bits"), "scenario()") == expected


def test_a_decode_event_of_a_supervisor_instruction_comes_before_the_privilege_check(shared_tree: Any) -> None:
    # privilege-check: in user mode, INVDCACHE with the EA value 0011001, which U-268 leaves unassigned, raises the
    # decode event.
    tree = shared_tree(["invdcache"])
    invdcache = encoded("110010", "11101000100" + "0011001")
    scenario = (
        FETCH_STATE
        + f"""
        val scenario : unit -> event
        function scenario() = {{
          fetch_ready();
          STATUS = [STATUS with PM = 0b0];
          {store(0x3000, invdcache)}
          PC = 0x0000000000003000;
          try {{ execute(fetch_instruction()); SINGLE_STEP }} catch {{ Event(e, _) => e }}
        }}
    """
    )
    assert tree.evaluate(scenario, "scenario()") == "INVALID_ADDRESSING_FORM"


def _rep(condition: str, counter: str) -> bytes:
    """REPcc with a condition and a counter register, as 4-bit values."""
    return encoded("110000", "1110111110" + condition + counter)


def _repeat(body: bytes, setup: str, steps: int, read: str, condition: str = "0000") -> str:
    """A scenario with REPcc R2 (condition) at 0x3000 and body after it: setup, then steps steps; it gives read."""
    return (
        FETCH_STATE
        + f"""
        val scenario : unit -> (bits(64), bits(64), bits(64), bits(1))
        function scenario() = {{
          fetch_ready();
          ECR = Mk_ECR_value(sail_zeros(64));
          ICAP = Mk_ICAP_value(sail_zeros(64));
          interrupt_pending = [||];
          interrupt_enabled = [||];
          nmi_posted = false;
          shutdown = false;
          LKH = sail_zeros(64);
          LKL = sail_zeros(64);
          LANDING_PENDING = 0b0;
          REPEAT_CONTROL = Mk_REPEAT_CONTROL_value(sail_zeros(64));
          {store(0x3000, _rep(condition, "0010") + body)}
          PC = 0x0000000000003000;
          {setup}
          foreach (i from 1 to {steps}) step();
          {read}
        }}
    """
    )


_ADD_R2_R5 = encoded("10", "00001" + "1" + "0010" + "0101")  # ADD.Q R2, R5
_ADD_R5_R2 = encoded("10", "00001" + "1" + "0101" + "0010")  # ADD.Q R5, R2
_ADD_R1_R5 = encoded("10", "00001" + "1" + "0001" + "0101")  # ADD.Q R1, R5


@pytest.mark.parametrize(
    ("body", "setup", "steps", "expected"),
    [
        # Iterations: REP R2, ADD.Q R2, R5 with R2 3 and R5 10 reads R2 as 3, 2 and 1; R5 becomes 16 and R2 0.
        (
            _ADD_R2_R5,
            "R2 = 0x0000000000000003; R5 = 0x000000000000000A;",
            4,
            "(0x0000000000000010, 0x0000000000000000, 0x0000000000003005, 0b0)",
        ),
        # With ADD.Q R5, R2 the body writes the counter register; that write has no effect.
        (
            _ADD_R5_R2,
            "R2 = 0x0000000000000003; R5 = 0x000000000000000A;",
            4,
            "(0x000000000000000A, 0x0000000000000000, 0x0000000000003005, 0b0)",
        ),
        # Starting a Repeat: a zero counter executes no iteration and continues after the body.
        (
            _ADD_R2_R5,
            "R2 = 0x0000000000000000; R5 = 0x000000000000000A;",
            1,
            "(0x000000000000000A, 0x0000000000000000, 0x0000000000003005, 0b0)",
        ),
        # Repeat State: while the repeat is in progress, PC holds the address of the body.
        (
            _ADD_R2_R5,
            "R2 = 0x0000000000000003; R5 = 0x000000000000000A;",
            2,
            "(0x000000000000000D, 0x0000000000000002, 0x0000000000003003, 0b1)",
        ),
    ],
)
def test_rep_executes_its_body_as_many_times_as_the_counter_holds(
    shared_tree: Any, body: bytes, setup: str, steps: int, expected: str
) -> None:
    tree = shared_tree(["repcc", "add"])
    scenario = _repeat(body, setup, steps, "(R5, R2, PC, REPEAT_CONTROL[ACTIVE])")
    assert tree.evaluate(scenario, "scenario()") == expected


def test_repne_ends_after_the_iteration_whose_observed_value_is_zero(shared_tree: Any) -> None:
    # Repeat Condition: ADD observes its destination. REPNE R2, ADD.Q R1, R5 with R1 = -1 and R5 = 2 writes 1, then 0;
    # Z of the second observed value is 1, so NE is false and the repeat ends with R2 14.
    tree = shared_tree(["repcc", "add"])
    setup = "R1 = 0xFFFFFFFFFFFFFFFF; R2 = 0x0000000000000010; R5 = 0x0000000000000002;"
    scenario = _repeat(_ADD_R1_R5, setup, 3, "(R5, R2, PC, REPEAT_CONTROL[ACTIVE])", condition="0011")
    assert tree.evaluate(scenario, "scenario()") == (
        "(0x0000000000000000, 0x000000000000000E, 0x0000000000003005, 0b0)"
    )


@pytest.mark.parametrize(
    ("body", "mode", "expected"),
    [
        # Starting a Repeat step 3: SYSCALL is not repeat eligible, although the counter is zero.
        (bytes([0x05]), "0b1", "RESERVED_INSTRUCTION_ENCODING"),
        # Step 4: MOVUC is a supervisor instruction, and the processor is in user mode.
        (encoded("110000", "10010" + "11" + "001" + "0001" + "0010"), "0b0", "PRIVILEGE_VIOLATION"),
    ],
)
def test_the_start_of_a_repeat_checks_the_body_also_when_the_counter_is_zero(
    shared_tree: Any, body: bytes, mode: str, expected: str
) -> None:
    tree = shared_tree(["repcc", "syscall", "movuc"])
    scenario = (
        FETCH_STATE
        + f"""
        val scenario : unit -> event
        function scenario() = {{
          fetch_ready();
          R2 = sail_zeros(64);
          {store(0x3000, _rep("0000", "0010") + body)}
          PC = 0x0000000000003000;
          let instruction = fetch_instruction();
          STATUS = [STATUS with PM = {mode}];
          try {{ execute(instruction); SINGLE_STEP }} catch {{ Event(e, _) => e }}
        }}
    """
    )
    assert tree.evaluate(scenario, "scenario()") == expected


def test_an_interrupt_between_two_iterations_saves_the_address_of_the_rep(shared_tree: Any) -> None:
    # Events During a Repeat: the boundary between two iterations admits an interrupt; the saved PC is the REP at
    # 0x3000, the counter holds its value after the first iteration, and the entry ends the repeat.
    tree = shared_tree(["repcc", "add"])
    scenario = (
        ENTRY_STATE
        + f"""
        val scenario : unit -> (bits(64), bits(64), bits(1))
        function scenario() = {{
          ready();
          CS = Mk_SEGMENT_value(0x0000000000003FFE);
          STATUS = [Mk_STATUS_value(0x0000) with IE = 0b1];
          ECR = [Mk_ECR_value(sail_zeros(64)) with V = 0b1, MAX_EDEPTH = 0xF];
          ICAP = Mk_ICAP_value(0x00000000000000FF);
          ITHRESH = Mk_ITHRESH_value(sail_zeros(64));
          interrupt_pending = [||];
          interrupt_enabled = [||];
          nmi_posted = false;
          UCTL = Mk_UCTL_value(sail_zeros(64));
          LKH = sail_zeros(64);
          LKL = sail_zeros(64);
          LANDING_PENDING = 0b0;
          REPEAT_CONTROL = Mk_REPEAT_CONTROL_value(sail_zeros(64));
          R2 = 0x0000000000000003;
          R5 = 0x000000000000000A;
          SP = 0x0000000000007000;
          {store(0x3000, _rep("0000", "0010") + _ADD_R2_R5)}
          PC = 0x0000000000003000;
          step();
          step();
          interrupt_pending = [|0x000003|];
          interrupt_enabled = [|0x000003|];
          step();
          (UPC, R2, REPEAT_CONTROL[ACTIVE])
        }}
    """
    )
    assert tree.evaluate(scenario, "scenario()") == "(0x0000000000003000, 0x0000000000000002, 0b0)"


def test_the_execution_of_an_unprivileged_instruction_in_user_mode_raises_no_privilege_event(shared_tree: Any) -> None:
    tree = shared_tree(["add"])
    add = encoded("10", "00001100010010")  # ADD.Q R1, R2
    scenario = execute_in_mode(add, "0b0", "R1 = 0x0000000000000011; R2 = 0x0000000000000022;", "R2")
    assert tree.evaluate(scenario, "scenario()") == "(SINGLE_STEP, 0x0000000000000033)"


def test_an_interrupt_before_the_landing_check_leaves_the_check_to_the_first_fetch_after_eret(shared_tree: Any) -> None:
    # cfi/landing-check: an admitted interrupt at the boundary before the landing check saves LANDING_PENDING and clears
    # the pending bit of its identity; after ERET the fetch at the returned PC makes the check.
    tree = shared_tree(["add", "cfiland"])
    scenario = (
        ENTRY_STATE
        + f"""
        val scenario : unit -> (bits(1), bits(1), bits(1), bits(32), bits(32))
        function scenario() = {{
          ready();
          CS = Mk_SEGMENT_value(0x0000000000003FFE);
          STATUS = [Mk_STATUS_value(0x0000) with PM = 0b1, EA = 0b1, EDEPTH = 0x1, UO = 0b1, IE = 0b1];
          ECR = [Mk_ECR_value(sail_zeros(64)) with V = 0b1, MAX_EDEPTH = 0xF];
          ICAP = Mk_ICAP_value(0x00000000000000FF);
          ITHRESH = Mk_ITHRESH_value(sail_zeros(64));
          interrupt_pending = [|0x000003|];
          interrupt_enabled = [|0x000003|];
          nmi_posted = false;
          {store(0x2000, encoded("10", "00001100010010"))}
          PC = 0x0000000000002000;
          SP = 0x0000000000088000;
          LANDING_PENDING = 0b1;
          step();
          let interrupt_code = emulator_read(64, SP + 0x0000000000000008, 4);
          let after_entry = LANDING_PENDING;
          let _ = event_return();
          PC = next_pc;
          let after_return = LANDING_PENDING;
          step();
          let landing_code = emulator_read(64, SP + 0x0000000000000008, 4);
          (if identity_in(0x000003, interrupt_pending) then 0b1 else 0b0, after_entry, after_return, interrupt_code,
           landing_code)
        }}
    """
    )
    code = int(tree.evaluate(scenario, "event_code(INDIRECT_LANDING_VIOLATION)"), 16)
    assert tree.evaluate(scenario, "scenario()") == f"(0b0, 0b0, 0b1, 0x01000003, 0x{code:08X})"


def test_the_step_executes_the_representative_instructions_in_order(shared_tree: Any) -> None:
    # U-012: each step fetches, decodes and executes the instruction at PC and advances PC by its length, or moves to
    # the target of a taken transfer.
    program = [
        encoded("10", "00001100010010"),  # ADD.Q R1, R2
        encoded("110010", "1111110001010011001000100100000011"),  # CMPXCHG.Q/ACQUIRE R1, R2, [R3]
        encoded("110010", "111011010100010001", bytes([0x01, 0x03])),  # WRCR R1, ITHRESH
        encoded("110000", "101000101000010010"),  # FADD.D F1, F2
        encoded("110001", "11111001100101000100100011"),  # FMADD.S F1, F2, F3
        encoded("110010", "1111110111101011111000010001000011"),  # VZIPLO.Q P1, V2, V3
        encoded("110001", "11110110011000001" + "1" + "0010" + "0100"),  # JEQ.Q R4
    ]
    stores = []
    address = 0x3000
    for data in program:
        stores.append(store(address, data))
        address += len(data)
    stores.append(store(0x4000, encoded("110010", "111011110000000010", bytes([0x10, 0x00]))))  # CALL +0x10
    tree = shared_tree(["add", "cmpxchg", "wrcr", "fadd", "fmadd", "vziplo", "jcc", "call"])
    newline = "\n          "
    scenario = f"""
        val scenario : unit -> bool
        function scenario() = {{
          pabits = 40;
          platform_device_base = sail_zeros(64);
          platform_device_limit = sail_zeros(64);
          PTCR = Mk_PTCR_value(sail_zeros(64));
          CS = Mk_SEGMENT_value(0x0000000000003FFE);
          DS = Mk_SEGMENT_value(0x0000000000003FFE);
          SS = Mk_SEGMENT_value(0x0000000000003FFE);
          STATUS = [Mk_STATUS_value(0x0000) with PM = 0b1];
          ECR = Mk_ECR_value(sail_zeros(64));
          ICAP = Mk_ICAP_value(sail_zeros(64));
          interrupt_pending = [||];
          interrupt_enabled = [||];
          nmi_posted = false;
          shutdown = false;
          FLAGS = Mk_FLAGS_value(0x0000);
          FSTATUS = Mk_FSTATUS_value(0x0000);
          LPA = Mk_LPA_value(sail_zeros(64));
          LKH = sail_zeros(64);
          LKL = sail_zeros(64);
          LANDING_PENDING = 0b0;
          max_vlen_log2_quadwords = 1;
          {ALL_EXTENSIONS}
          VSTATUS = Mk_VSTATUS_value(0x0001);
          R1 = 0x0000000000000011;
          R2 = 0x0000000000000022;
          R3 = 0x0000000000005000;
          R4 = 0x0000000000004000;
          F1 = 0x3FF0000000000000;
          F2 = 0x4000000000000000;
          F3 = 0x000000003F800000;
          P1 = sail_ones(sizeof(PREDICATE_width));
          V2 = sail_zero_extend(0x0000000000000004_0000000000000003, sizeof(VECTOR_width));
          V3 = sail_zero_extend(0x0000000000000002_0000000000000001, sizeof(VECTOR_width));
          SP = 0x0000000000008000;
          {store(0x5000, (0x11).to_bytes(8, "little"))}
          {newline.join(stores)}
          PC = 0x0000000000003000;
          foreach (i from 1 to 8) step();
          not(shutdown) & PC == 0x0000000000004010 & R1 == 0x0000000000000011 & R2 == 0x0000000000000033
          & emulator_read(64, 0x0000000000005000, 8) == 0x0000000000000033 & ITHRESH.bits == 0x0000000000000011
          & F2 == 0x4008000000000000 & F3 == 0x000000003F800000
          & V3[127 .. 0] == 0x0000000000000003_0000000000000001
          & SP == 0x0000000000007FF8 & emulator_read(64, 0x0000000000007FF8, 8) == 0x0000000000004005
        }}
    """
    assert tree.evaluate(scenario, "scenario()") == "true"


@pytest.mark.parametrize(
    ("flags", "displacement", "expected"),
    [
        (0x0008, 0x00, 0x3000),  # JEQ . taken: the next instruction is the Jcc itself.
        (0x0008, 0x10, 0x3010),  # taken: the address of the Jcc plus the displacement.
        (0x0000, 0x10, 0x3002),  # not taken: the following instruction.
    ],
)
def test_a_step_of_a_relative_jcc_moves_pc_to_its_next_instruction(
    shared_tree: Any, flags: int, displacement: int, expected: int
) -> None:
    # U-221, U-012: a relative Jcc executes through the step; PC takes the address that the instruction gives, also when
    # that address is its own.
    tree = shared_tree(["jcc"])
    jcc = encoded("10", "11" + "0010" + f"{displacement:08b}")
    scenario = f"""
        val scenario : unit -> bits(64)
        function scenario() = {{
          pabits = 40;
          platform_device_base = sail_zeros(64);
          platform_device_limit = sail_zeros(64);
          PTCR = Mk_PTCR_value(sail_zeros(64));
          CS = Mk_SEGMENT_value(0x0000000000003FFE);
          STATUS = [Mk_STATUS_value(0x0000) with PM = 0b1];
          ECR = Mk_ECR_value(sail_zeros(64));
          ICAP = Mk_ICAP_value(sail_zeros(64));
          interrupt_pending = [||];
          interrupt_enabled = [||];
          nmi_posted = false;
          shutdown = false;
          LKH = sail_zeros(64);
          LKL = sail_zeros(64);
          LANDING_PENDING = 0b0;
          FLAGS = Mk_FLAGS_value(0x{flags:04X});
          {store(0x3000, jcc)}
          PC = 0x0000000000003000;
          step();
          PC
        }}
    """
    assert tree.evaluate(scenario, "scenario()") == f"0x{expected:016X}"


def _cpuid(setup: str, selector: str) -> str:
    return f"""
        val scenario : unit -> bits(64)
        function scenario() = {{
          {setup}
          cpuid_result({selector})
        }}
    """


def test_the_pabits_field_of_cpuid_is_the_pabits_parameter(shared_tree: Any) -> None:
    # implementation-defined-values: class 2, leaf 3 (ADDRESS_WIDTHS), index 1 (PARAMETERS) with pabits 40.
    tree = shared_tree(["add"])
    assert tree.evaluate(_cpuid("pabits = 40;", "0x0000000200030001"), "scenario()") == "0x0000000000000028"


def test_an_implementation_parameter_outside_its_range_is_rejected(shared_tree: Any) -> None:
    # implementation-defined-values: PABITS is from 32 through 56.
    tree = shared_tree(["add"])
    with pytest.raises(AssertionError, match="Type error"):
        tree.evaluate(_cpuid("pabits = 57;", "0x0000000200030001"), "scenario()")


def test_a_cpuid_field_names_a_parameter_that_the_model_declares(make_tree: Any) -> None:
    tree = make_tree(["add"])
    tree.replace(
        "isa/cpuid/classes/implementation/leaves/address_widths/indices/parameters/index.yaml",
        "parameter: pabits",
        "parameter: physical_bits",
    )
    with pytest.raises(LoadError, match="PABITS: the parameter physical_bits is not a register"):
        tree.reference()


@pytest.mark.parametrize(
    ("selector", "expected"),
    [
        ("0x0000000000000000", "0x0000000200010012"),  # root leaf: MAX_CLASS 2, MAX_LEAF 1, MAX_INDEX 18
        ("0x0000000100000000", "0x0000000000060001"),  # extension directory: MAX_LEAF 6 (CFI), MAX_INDEX 1
        ("0x0000000200010000", "0x0000000000000003"),  # cache topology with two descriptors: MAX_INDEX 3
        ("0x0000000200010003", "0x000000000000018B"),  # the second descriptor
        ("0x0000000200010004", "0x0000000000000000"),  # past the last descriptor
        ("0x0000000000000003", "0x006B636F72646542"),  # VENDOR_NAME "Bedrock"
        ("0x0000000300000000", "0x0000000000000000"),  # a class that no declaration gives
    ],
)
def test_cpuid_gives_the_header_and_the_results_of_a_leaf(shared_tree: Any, selector: str, expected: str) -> None:
    # CPUID Feature Discovery chapter: Query Model section and the examples of the leaf descriptions.
    tree = shared_tree(["add"])
    setup = (
        "maintenance_granule_bytes = 64;"
        " CPUID_CACHE_TOPOLOGY_DESCRIPTORS = [|0x0000000000000185, 0x000000000000018B|];"
        " CPUID_BASE_IDENTITY_VENDOR_NAME = [|0x006B636F72646542|];"
        f" CPUID_BASE_IDENTITY_PROCESSOR_NAME = [|{', '.join(['0x0000000000000000'] * 8)}|];"
    )
    assert tree.evaluate(_cpuid(setup, selector), "scenario()") == expected


def test_architecture_id_is_0_whatever_the_implementation_value(shared_tree: Any) -> None:
    # This specification is a definition before its release, so ARCHITECTURE_ID (bits 47..32) is 0.
    tree = shared_tree(["add"])
    setup = "CPUID_BASE_IDENTITY_IDENTITY = Mk_CPUID_BASE_IDENTITY_IDENTITY_value(0x0003FFFFFFFFFFFF);"
    assert tree.evaluate(_cpuid(setup, "0x0000000000000001"), "scenario()") == "0x00030000FFFFFFFF"


_NAMES = f"CPUID_BASE_IDENTITY_PROCESSOR_NAME = [|{', '.join(['0x0000000000000000'] * 8)}|];"


@pytest.mark.parametrize(
    ("setup", "selector"),
    [
        # VENDOR_ID with the final byte 0x7F.
        ("CPUID_BASE_IDENTITY_IDENTITY = Mk_CPUID_BASE_IDENTITY_IDENTITY_value(0x007F000000000000);", "0x01"),
        # A vendor name with a nonzero byte after its terminator: "B", 0, "e".
        (f"CPUID_BASE_IDENTITY_VENDOR_NAME = [|0x0000000000650042|]; {_NAMES}", "0x03"),
        # A vendor name with the overlong form 0xC0 0x80 of the zero code point.
        (f"CPUID_BASE_IDENTITY_VENDOR_NAME = [|0x00000000000080C0|]; {_NAMES}", "0x03"),
        # Two descriptors with the same level and type.
        (
            "maintenance_granule_bytes = 64;"
            " CPUID_CACHE_TOPOLOGY_DESCRIPTORS = [|0x0000000000000185, 0x0000000000000185|];",
            "0x0000000200010002",
        ),
        # A line of 128 bytes with a maintenance granule of 64 bytes.
        (
            "maintenance_granule_bytes = 64; CPUID_CACHE_TOPOLOGY_DESCRIPTORS = [|0x00000000000001C5|];",
            "0x0000000200010002",
        ),
        # An atomicity granule of 12 bytes.
        (
            "CPUID_ACCESS_ATOMICITY_PARAMETERS = Mk_CPUID_ACCESS_ATOMICITY_PARAMETERS_value(0x000000000000000C);",
            "0x0000000200040001",
        ),
        # TICKS_PER_SECOND 0.
        ("CPUID_TIMEBASE_PARAMETERS = Mk_CPUID_TIMEBASE_PARAMETERS_value(sail_zeros(64));", "0x0000000200050001"),
        # Neither LA45 nor LA56.
        (
            "CPUID_ADDRESS_WIDTHS_TRANSLATION_FORMATS ="
            " Mk_CPUID_ADDRESS_WIDTHS_TRANSLATION_FORMATS_value(sail_zeros(64));",
            "0x0000000200030002",
        ),
    ],
)
def test_cpuid_rejects_an_implementation_value_that_its_index_does_not_allow(
    shared_tree: Any, setup: str, selector: str
) -> None:
    # implementation-defined-values: a value outside what the description of its index allows.
    tree = shared_tree(["add"])
    with pytest.raises(AssertionError, match="does not allow"):
        tree.evaluate(_cpuid(setup, f"0x{int(selector, 16):016X}"), "scenario()")


@pytest.mark.parametrize(
    ("setup", "selector", "expected"),
    [
        # The vendor name U+10FFFF, the greatest code point: 0xF4 0x8F 0xBF 0xBF.
        (f"CPUID_BASE_IDENTITY_VENDOR_NAME = [|0x00000000BFBF8FF4|]; {_NAMES}", "0x03", "0x00000000BFBF8FF4"),
        # A line as large as the maintenance granule.
        (
            "maintenance_granule_bytes = 64; CPUID_CACHE_TOPOLOGY_DESCRIPTORS = [|0x0000000000000185|];",
            "0x0000000200010002",
            "0x185",
        ),
        # An atomicity granule of 4096 bytes.
        (
            "CPUID_ACCESS_ATOMICITY_PARAMETERS = Mk_CPUID_ACCESS_ATOMICITY_PARAMETERS_value(0x0000000000001000);",
            "0x0000000200040001",
            "0x1000",
        ),
    ],
)
def test_cpuid_takes_an_implementation_value_that_its_index_allows(
    shared_tree: Any, setup: str, selector: str, expected: str
) -> None:
    tree = shared_tree(["add"])
    result = tree.evaluate(_cpuid(setup, f"0x{int(selector, 16):016X}"), "scenario()")
    assert result == f"0x{int(expected, 16):016X}"


@pytest.mark.parametrize(
    ("selector", "expected"),
    [
        ("0x8000000000000001", "0x0000000000001234"),  # the listed implementation-defined result
        ("0x8000000000000002", "0x0000000000000000"),  # an implementation-defined selector that the list does not name
        ("0x0000000000000000", "0x8000000000010012"),  # the root leaf: MAX_CLASS is the implementation-defined class
    ],
)
def test_an_implementation_defined_class_gives_its_implementation_values(
    shared_tree: Any, selector: str, expected: str
) -> None:
    tree = shared_tree(["add"])
    setup = f"cpuid_implementation_results = [|(0x8000000000000001, 0x0000000000001234)|]; {_NAMES}"
    assert tree.evaluate(_cpuid(setup, selector), "scenario()") == expected


_FADD_D = instruction_record("110000", "101000101000010010")  # FADD.D F1, F2


@pytest.mark.parametrize(("available", "expected"), [("0b0", "UNAVAILABLE_INSTRUCTION_EXTENSION"), ("0b1", "true")])
def test_decode_raises_unavailable_instruction_extension_while_a_required_bit_is_0(
    shared_tree: Any, available: str, expected: str
) -> None:
    # generated-declarations: the FP availability bit decides whether FADD decodes.
    tree = shared_tree(["fadd"])
    scenario = f"""
        val scenario : unit -> string
        function scenario() = {{
          CPUID_EXTENSION_DIRECTORY_FEATURES = [Mk_CPUID_EXTENSION_DIRECTORY_FEATURES_value(sail_zeros(64))
            with FP = {available}];
          try {{
            match decode({_FADD_D}) {{ FADD_FORM0(_) => "true", _ => "false" }}
          }}
            catch {{ Event(UNAVAILABLE_INSTRUCTION_EXTENSION, _) => "UNAVAILABLE_INSTRUCTION_EXTENSION", _ => "other" }}
        }}
    """
    assert tree.evaluate(scenario, "scenario()") == f'"{expected}"'


@pytest.mark.parametrize(
    ("available", "expected"), [("0b0", "UNAVAILABLE_INSTRUCTION_EXTENSION"), ("0b1", "RESERVED_INSTRUCTION_ENCODING")]
)
def test_the_availability_check_comes_before_the_field_value_check(
    shared_tree: Any, available: str, expected: str
) -> None:
    # Decode Results section items 5 and 6: BFEXTU.B with lsb 4 and width 7, whose sum is not below 8.
    tree = shared_tree(["bfextu"])
    record = instruction_record("110010", "111111000010" + "00" + "000100" + "000111" + "0001" + "0010")
    scenario = f"""
        val scenario : unit -> event
        function scenario() = {{
          CPUID_BASE_INSTRUCTIONS_FEATURES = [Mk_CPUID_BASE_INSTRUCTIONS_FEATURES_value(sail_zeros(64))
            with BF = {available}];
          try {{ let _ = decode({record}); SINGLE_STEP }} catch {{ Event(raised, _) => raised }}
        }}
    """
    assert tree.evaluate(scenario, "scenario()") == expected


def test_two_forms_with_the_same_fixed_bits_require_the_same_cpuid_bits(make_tree: Any) -> None:
    # SET and SETcc share fixed bits; a CPUID bit that only SETcc requires leaves the decode undecided.
    tree = make_tree(["set", "setcc"])
    tree.replace(
        "isa/instructions/setcc/instruction.yaml",
        "privilege: unprivileged",
        "privilege: unprivileged\nrequired_cpuid: [isa/cpuid/classes/BASE/BASE_INSTRUCTIONS/FEATURES#CRC]",
    )
    with pytest.raises(LoadError, match="match the same fixed bits and require other CPUID bits"):
        tree.reference()


_FSINA_D = instruction_record("110001", "11111001111010100100010010")  # FSINA.D F1, F2


@pytest.mark.parametrize(
    ("present", "expected"), [("0b0", "(INVALID_OPERAND_RELATION, true)"), ("0b1", "(SINGLE_STEP, false)")]
)
def test_an_approximate_instruction_whose_contract_is_absent_raises_invalid_operand_relation(
    make_tree: Any, present: str, expected: str
) -> None:
    # FPTRANSA Discovery section: PRESENT clear raises the event before any access to an operand.
    tree = make_tree(["fsina"])
    tree.write(
        "isa/extensions/fptransa/instructions/fsina/instruction.sail",
        """\
        val FSINA : forall 'n, 'n in {32, 64}. (int('n), operand('n), operand('n)) -> unit
        function FSINA(size, src, dst) = write(dst, read(src))
        """,
    )
    scenario = f"""
        val scenario : unit -> (event, bool)
        function scenario() = {{
          STATUS = Mk_STATUS_value(0x0000);
          CPUID_EXTENSION_DIRECTORY_FEATURES = [Mk_CPUID_EXTENSION_DIRECTORY_FEATURES_value(sail_zeros(64))
            with FP = 0b1, FPTRANSA = 0b1];
          CPUID_FPTRANSA_FSINA = [Mk_CPUID_FPTRANSA_FSINA_value(0x0000000001000100) with PRESENT = {present}];
          F1 = 0x0000000000000011;
          F2 = 0x0000000000000022;
          let raised : event = try {{ execute(decode({_FSINA_D})); SINGLE_STEP }} catch {{ Event(e, _) => e }};
          (raised, F2 == 0x0000000000000022)
        }}
    """
    assert tree.evaluate(scenario, "scenario()") == expected


@pytest.mark.parametrize(
    ("member", "path", "body"),
    [
        ("rfence", "isa/instructions/RFENCE", "fence(FENCE_READ)"),
        (
            "invpage",
            "isa/instructions/INVPAGE",
            "invalidate_page(linear_address(address))",
        ),
        ("invdcache", "isa/instructions/INVDCACHE", "maintain_cache(CACHE_INVALIDATE_DATA, address)"),
    ],
)
def test_a_memory_system_effect_is_one_named_event(shared_tree: Any, member: str, path: str, body: str) -> None:
    # memory-system-effects: the body of a fence, a TLB invalidation and a cache maintenance is one event.
    tree = shared_tree([member])
    assert tree.reference().operations[path].body == body


def test_rfence_changes_no_register_flag_or_memory_value(shared_tree: Any) -> None:
    tree = shared_tree(["rfence"])
    scenario = """
        val scenario : unit -> bool
        function scenario() = {
          R1 = 0x0000000000000011;
          FLAGS = Mk_FLAGS_value(0x0005);
          let _ = emulator_write(64, 0x0000000000002000, 8, 0x0102030405060708);
          RFENCE();
          R1 == 0x0000000000000011 & FLAGS.bits == 0x0005
          & emulator_read(64, 0x0000000000002000, 8) == 0x0102030405060708
        }
    """
    assert tree.evaluate(scenario, "scenario()") == "true"


def test_the_linear_address_of_invpage_is_the_segment_pre_translation_or_the_register(shared_tree: Any) -> None:
    # memory-system-effects: the linear address of a memory source through a window of base 0x4000, and of a register.
    tree = shared_tree(["invpage"])
    scenario = """
        val scenario : unit -> (bits(64), bits(64))
        function scenario() = {
          DS = Mk_SEGMENT_value(0x0000000000007FFE);
          R1 = 0x0000000000123456;
          let location : address = implicit_location(ref DS, 0x0000000000000010);
          (linear_address(Memory(location)), linear_address(GENERAL(ref R1)))
        }
    """
    assert tree.evaluate(scenario, "scenario()") == "(0x0000000000004010, 0x0000000000123456)"


@pytest.mark.parametrize(
    ("leaf", "expected"),
    [
        ("0x000000000080000D", "(SINGLE_STEP, 0x0000000000812340)"),  # an RW leaf: the block of 0x812345
        ("0x0000000000000000", "(PAGE_NOT_PRESENT, 0x0000000000000000)"),  # no present leaf
        ("0x0000000000800001", "(PAGE_PERMISSION_VIOLATION, 0x0000000000000000)"),  # a read-only leaf
    ],
)
def test_invdcache_translates_its_address_before_the_event(shared_tree: Any, leaf: str, expected: str) -> None:
    # memory-system-effects: the translation checks of EA come before the cache-maintenance event, which names the
    # physical maintenance block; the memory value does not change.
    tree = shared_tree(["invdcache"])
    scenario = (
        PAGED
        + f"""
        val scenario : unit -> (event, bits(64))
        function scenario() = {{
          paged({leaf});
          let location : address = implicit_location(ref DS, 0x0000000000812345);
          let raised : event = try {{ INVDCACHE(location); SINGLE_STEP }} catch {{ Event(e, _) => e }};
          let block : bits(64) = try {{ cache_block(CACHE_INVALIDATE_DATA, location, user_domain()).block }} catch {{
            Event(_, _) => sail_zeros(64)
          }};
          assert(emulator_read(64, 0x0000000000812340, 8) == 0x0102030405060708);
          (raised, block)
        }}
    """
    )
    assert tree.evaluate(scenario, "scenario()") == expected


@pytest.mark.parametrize(
    ("ascr", "expected"), [("0x0000000000050001", "Some(0x0005)"), ("0x0000000000050000", "None(())")]
)
def test_the_tlb_context_of_invpage_is_the_asid_while_ae_is_1(shared_tree: Any, ascr: str, expected: str) -> None:
    # TLBs section: the ASID is part of the identity of an entry that is not global only while AE is 1.
    tree = shared_tree(["invpage"])
    scenario = f"""
        val scenario : unit -> option(bits(16))
        function scenario() = {{
          ASCR = Mk_ASCR_value({ascr});
          current_tlb_context()
        }}
    """
    assert tree.evaluate(scenario, "scenario()") == expected


_SYSCALL = encoded("0", "0000101")
_ERET = encoded("0", "0000100")


def test_syscall_enters_system_call_and_eret_returns_through_the_user_context_bank(shared_tree: Any) -> None:
    # The System Calls example through the step: SYSCALL at 0x400010 enters at EPC with UPC 0x400011, UINFO 3 and SP
    # from SSP; ERET at EPC returns to 0x400011 with the saved FLAGS and SP.
    tree = shared_tree(["syscall", "eret"])
    scenario = (
        ENTRY_STATE
        + STEP_STATE
        + f"""
        val scenario : unit -> (bool, bool)
        function scenario() = {{
          ready();
          step_ready();
          STATUS = Mk_STATUS_value(0x0000);
          FLAGS = Mk_FLAGS_value(0x0005);
          SP = 0x0000000000007000;
          {store(0x400010, _SYSCALL)}
          {store(0x1000, _ERET)}
          PC = 0x0000000000400010;
          step();
          let entered = PC == 0x0000000000001000 & UPC == 0x0000000000400011 & UINFO.bits == 0x0000000000000003
            & SP == 0x0000000000080000 & STATUS[EDEPTH] == 0x1 & STATUS[UO] == 0b1 & STATUS[PM] == 0b1;
          FLAGS = Mk_FLAGS_value(0x0000);
          step();
          (entered, PC == 0x0000000000400011 & SP == 0x0000000000007000 & FLAGS.bits == 0x0005
            & STATUS.bits == 0x0000 & UCTL[V] == 0b0)
        }}
    """
    )
    assert tree.evaluate(scenario, "scenario()") == "(true, true)"


def test_eret_restores_a_nested_event_from_its_frame(shared_tree: Any) -> None:
    # ERET steps 3 to 6: a stacked return of a nested PAGE_NOT_PRESENT restores PC, SP, STATUS and the saved FLAGS.
    tree = shared_tree(["syscall", "eret"])
    scenario = (
        ENTRY_STATE
        + """
        val scenario : unit -> bool
        function scenario() = {
          ready();
          STATUS = [Mk_STATUS_value(0x0000) with PM = 0b1, EA = 0b1, EDEPTH = 0x1, UO = 0b1];
          FLAGS = Mk_FLAGS_value(0x0003);
          SP = 0x0000000000088000;
          let addresses : exception_addresses = struct {
            instruction = 0x0000000000002000, following = 0x0000000000002004, source = sail_zeros(64)
          };
          deliver(exception_delivery(PAGE_NOT_PRESENT, addresses, no_payload));
          FLAGS = Mk_FLAGS_value(0x0000);
          ERET();
          next_pc == 0x0000000000002000 & SP == 0x0000000000088000 & FLAGS.bits == 0x0003 & STATUS[EDEPTH] == 0x1
        }
    """
    )
    assert tree.evaluate(scenario, "scenario()") == "true"


@pytest.mark.parametrize(
    ("setup", "selector", "expected"),
    [
        ("", "0xFFFF", "(INVALID_CONTROL_SELECTOR, 0x0000000000000022)"),  # an unassigned selector
        # WRCR writes PTCR, then RDCR reads it.
        ("write_control_register(0x0000, 0x0000000000100005);", "0x0000", "(SINGLE_STEP, 0x0000000000100005)"),
    ],
)
def test_rdcr_reads_the_control_register_of_its_selector(
    shared_tree: Any, setup: str, selector: str, expected: str
) -> None:
    # generated-declarations: the reads of RDCR.
    tree = shared_tree(["rdcr", "wrcr"])
    scenario = f"""
        val scenario : unit -> (event, bits(64))
        function scenario() = {{
          pabits = 40;
          PTCR = Mk_PTCR_value(sail_zeros(64));
          CPUID_ADDRESS_WIDTHS_TRANSLATION_FORMATS = [
            Mk_CPUID_ADDRESS_WIDTHS_TRANSLATION_FORMATS_value(sail_zeros(64)) with LA45 = 0b1
          ];
          {setup}
          R2 = 0x0000000000000022;
          let raised : event = try {{ RDCR({selector}, GENERAL(ref R2)); SINGLE_STEP }} catch {{ Event(e, _) => e }};
          (raised, R2)
        }}
    """
    assert tree.evaluate(scenario, "scenario()") == expected


def test_cpuid_replaces_the_query_selector_with_its_result(shared_tree: Any) -> None:
    # CPUID semantics with the ADDRESS_WIDTHS example: PABITS 40.
    tree = shared_tree(["cpuid"])
    scenario = """
        val scenario : unit -> bits(64)
        function scenario() = {
          pabits = 40;
          R1 = 0x0000000200030001;
          CPUID(GENERAL(ref R1));
          R1
        }
    """
    assert tree.evaluate(scenario, "scenario()") == "0x0000000000000028"


@pytest.mark.parametrize(
    ("deadline", "identity", "expected"),
    [
        # Time examples with T = 0xFFFFFFFFFFFFFF00: the distance 0x200 arms the timer.
        ("0x0000000000000100", "0x0000000000000005", "(SINGLE_STEP, 0x0000000000000100, 0x000000000000000B, false)"),
        # The distance -0x100 posts the identity, and the timer stays disarmed.
        ("0xFFFFFFFFFFFFFE00", "0x0000000000000005", "(SINGLE_STEP, 0x0000000000000000, 0x0000000000000000, true)"),
        # An identity outside 1 through MAX_ID changes no timer state.
        (
            "0x0000000000000100",
            "0x0000000000000011",
            "(INVALID_CONTROL_VALUE, 0x0000000000000000, 0x0000000000000000, false)",
        ),
    ],
)
def test_tarm_arms_the_timer_or_posts_its_identity(
    shared_tree: Any, deadline: str, identity: str, expected: str
) -> None:
    tree = shared_tree(["tarm"])
    scenario = f"""
        val scenario : unit -> (event, bits(64), bits(64), bool)
        function scenario() = {{
          ICAP = Mk_ICAP_value(0x0000000000000010);
          TIMEBASE = 0xFFFFFFFFFFFFFF00;
          DEADLINE = sail_zeros(64);
          DEADLINE_CONTROL = Mk_DEADLINE_CONTROL_value(sail_zeros(64));
          interrupt_pending = [||];
          R1 = {deadline};
          R2 = {identity};
          let raised : event = try {{ TARM(GENERAL(ref R1), GENERAL(ref R2)); SINGLE_STEP }}
            catch {{ Event(e, _) => e }};
          (raised, DEADLINE, DEADLINE_CONTROL.bits, identity_in(0x000005, interrupt_pending))
        }}
    """
    assert tree.evaluate(scenario, "scenario()") == expected


@pytest.mark.parametrize(
    ("setup", "source", "expected"),
    [
        # The Paging example: 0x812345 translates to 0x812345, Z is 1 and the walk leaves A clear.
        ("paged(0x000000000080002D);", "0x0000000000812345", "(0x0000000000812345, 0x0008, 0b0)"),
        # A leaf that is not present: the result is 0 and Z is 0.
        ("paged(0x0000000000000000);", "0x0000000000812345", "(0x0000000000000000, 0x0000, 0b0)"),
        # A noncanonical address of LA45.
        ("paged(0x000000000080002D);", "0x0000400000000000", "(0x0000000000000000, 0x0000, 0b0)"),
        # Paging disabled: an address below 2^40, then one that is not.
        (
            "pabits = 40; PTCR = Mk_PTCR_value(sail_zeros(64));",
            "0x000000FFFFFFFFFF",
            "(0x000000FFFFFFFFFF, 0x0008, 0b0)",
        ),
        (
            "pabits = 40; PTCR = Mk_PTCR_value(sail_zeros(64));",
            "0x0000010000000000",
            "(0x0000000000000000, 0x0000, 0b0)",
        ),
    ],
)
def test_vtop_gives_the_current_translation_without_changing_a_descriptor(
    shared_tree: Any, setup: str, source: str, expected: str
) -> None:
    tree = shared_tree(["vtop"])
    scenario = (
        PAGED
        + f"""
        val scenario : unit -> (bits(64), bits(16), bits(1))
        function scenario() = {{
          descriptor_write(1064968, sail_zeros(64));
          {setup}
          FLAGS = Mk_FLAGS_value(0x000E);
          R1 = {source};
          R2 = 0x0000000000000022;
          VTOP(GENERAL(ref R1), GENERAL(ref R2));
          (R2, FLAGS.bits, Mk_PAGE_TABLE_LEAF(descriptor_read(1064968))[A])
        }}
    """
    )
    assert tree.evaluate(scenario, "scenario()") == expected


# The slots of the base user-state record from the lowest address: the Sail that sets each register, and its slot value.
_USER_RECORD = [
    *((f"R{index} = 0x{0x1100 + index:016X};", f"0x{0x1100 + index:016X}") for index in range(16)),
    *(
        (f"GS{index} = Mk_SEGMENT_value(0x{0x3FFE + 0x10000 * index:016X});", f"0x{0x3FFE + 0x10000 * index:016X}")
        for index in range(5)
    ),
    ("FLAGS = Mk_FLAGS_value(0x0005);", "0x0000000000000005"),
    ("LPC = 0x0000000000004005;", "0x0000000000004005"),
    ("LPA = Mk_LPA_value(0x8000000000000000);", "0x8000000000000000"),
]


@pytest.mark.parametrize(("address", "expected"), [(0x2000, "SINGLE_STEP"), (0x2004, "ALIGNMENT_FAULT")])
def test_save_writes_the_base_user_state_record(shared_tree: Any, address: int, expected: str) -> None:
    # State Records chapter: R0 through R15, GS0 through GS4, FLAGS, LPC and LPA from the lowest address, 192 bytes,
    # aligned to 8. SAVE R1 saves the address in the slot of R1; a misaligned record raises the event before any byte
    # is written.
    tree = shared_tree(["save"])
    saved = [int(value, 16) for _, value in _USER_RECORD]
    saved[1] = address
    if expected != "SINGLE_STEP":
        saved = [0] * len(saved)
    record = sum(value << 64 * index for index, value in enumerate(saved))
    check = f"emulator_read(64, 0x0000000000002000, 192) == 0x{record:0384X}"
    newline = "\n          "
    scenario = f"""
        val scenario : unit -> (event, bool)
        function scenario() = {{
          pabits = 40;
          PTCR = Mk_PTCR_value(sail_zeros(64));
          platform_device_base = sail_zeros(64);
          platform_device_limit = sail_zeros(64);
          STATUS = Mk_STATUS_value(0x0000);
          DS = Mk_SEGMENT_value(0x0000000000003FFE);
          {newline.join(setup for setup, _ in _USER_RECORD)}
          R1 = 0x{address:016X};
          let raised : event = try {{ SAVE(GENERAL(ref R1)); SINGLE_STEP }} catch {{ Event(e, _) => e }};
          (raised, {check})
        }}
    """
    assert tree.evaluate(scenario, "scenario()") == f"({expected}, true)"


def test_syscall_in_supervisor_mode_stores_a_frame(shared_tree: Any) -> None:
    # System Calls section: in supervisor mode, SYSCALL makes a supervisor-origin entry, which stores the BASIC frame
    # below SP with the saved PC after SYSCALL and does not change the user context bank.
    tree = shared_tree(["syscall", "eret"])
    scenario = (
        ENTRY_STATE
        + STEP_STATE
        + f"""
        val scenario : unit -> bool
        function scenario() = {{
          ready();
          step_ready();
          STATUS = [Mk_STATUS_value(0x0000) with PM = 0b1];
          UPC = 0x0000000000000777;
          SP = 0x0000000000088000;
          {store(0x2000, _SYSCALL)}
          PC = 0x0000000000002000;
          step();
          let header = FRAME_of_bits(emulator_read(64, SP, 64));
          PC == 0x0000000000001000 & UPC == 0x0000000000000777 & UCTL[V] == 0b0 & SP == 0x0000000000087FC0
          & header.SAVED_PC == 0x0000000000002001 & STATUS[EDEPTH] == 0x1
        }}
    """
    )
    assert tree.evaluate(scenario, "scenario()") == "true"


@pytest.mark.parametrize(
    ("constant", "expected"),
    [
        # FMOVCR.S F2 with the ID 0x10, PI in the constant table.
        (0x10, "SINGLE_STEP"),
        # Decode Results item 6: an ID that the table does not give is a value that the operand does not allow, also
        # one whose low six bits are the ID of a constant (0x41 is not NEG_ZERO).
        (0x0A, "RESERVED_INSTRUCTION_ENCODING"),
        (0x41, "RESERVED_INSTRUCTION_ENCODING"),
    ],
)
def test_a_payload_table_operand_allows_only_the_values_of_its_table(
    shared_tree: Any, constant: int, expected: str
) -> None:
    tree = shared_tree(["fmovcr"])
    record = instruction_record("110001", "11101100100" + "0" + "00" + "0010", bytes([constant]))
    scenario = f"""
        val scenario : unit -> event
        function scenario() = {{
          {ALL_EXTENSIONS}
          try {{
            match decode({record}) {{
              FMOVCR_FORM0(o) => if o.fconst_id == FMOVCR_CONSTANT_PI then SINGLE_STEP else INVALID_OPCODE,
              _ => INVALID_OPCODE,
            }}
          }} catch {{ Event(raised, _) => raised }}
        }}
    """
    assert tree.evaluate(scenario, "scenario()") == expected
