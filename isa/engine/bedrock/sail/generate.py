"""The Sail that the declarations give (U-012): register declarations, the enumerations of value tables and events,
stack record types, the page-table descriptors, levels and paging formats, the words of a trigger slot, the operand
type of instruction bodies and its reads and writes, the control-register write by selector (U-070, U-071), the FLAGS
write of each instruction (U-119), the stack record writes and the state of the model.

The Sail beside a control register's declaration (CONTROL_REGISTER_FILE) gives what its declaration does not, as
functions with these names; the control-register write calls each one that the file declares:
- writable_<NAME>() is false while WRCR has no control register at the selector of the register.
- validate_<NAME>(value) raises the events of the value and transition conditions of the register.
- commit_<NAME>(value) commits the value and its side effects. Without it, the register takes the value.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Iterable, Iterator
from pathlib import Path, PurePosixPath
from typing import Any

from bedrock.control_register import ControlRegister
from bedrock.debug import WORD_BITS, TriggerSlot
from bedrock.ea.profile import EaProfile
from bedrock.entity import Entity
from bedrock.errors import LoadError
from bedrock.event import Event
from bedrock.event.error_code import ErrorCode
from bedrock.event.event_class import EventClass
from bedrock.event.frame import EventFrame, FramePackedSlot
from bedrock.event.frame_type import FrameType
from bedrock.event.saved_pc import SavedPc
from bedrock.format.formatted import FormattedLayoutMixin
from bedrock.instruction import Instruction
from bedrock.instruction.flags import FlagEffect
from bedrock.instruction.form import Form
from bedrock.instruction.operand.fixed_register import FixedRegisterOperand
from bedrock.instruction.operand.group import GroupOperand
from bedrock.instruction.operand.group.register_pair import RegisterPairOperand
from bedrock.instruction.privilege import Privilege
from bedrock.isa import IsaSpec
from bedrock.page_table import LevelFieldKind, PageTable
from bedrock.register import Register, RegisterRole
from bedrock.register.group import RegisterGroup
from bedrock.register.width import WidthRule
from bedrock.sail import cpuid
from bedrock.size import Size
from bedrock.slot_record.field import PresenceField
from bedrock.slot_record.slot import RegisterSlot
from bedrock.stack_record import StackRecord
from bedrock.state_record import StateRecord
from bedrock.value_table import ValueTable

INSTRUCTION_FILE = "instruction.sail"
# The bits of the displacement of a relative target in an operand, sign-extended.
RELATIVE_BITS = 64
# The Sail beside a register group's group.yaml.
GROUP_FILE = "group.sail"
# The Sail beside a control register's control_register.yaml.
CONTROL_REGISTER_FILE = "control_register.sail"
# The Sail of a unit's events, relative to the unit's root.
EVENT_FILE = "event/event.sail"
# The hooks of event entry and return that the Sail of a unit's events can declare as <hook>_<UNIT>, by whether each
# takes a value and whether it gives one.
EVENT_HOOKS = {
    "frame_control": (True, True),
    "user_info": (True, True),
    "enter": (False, False),
    "stacked_return": (True, False),
    "bank_return": (True, False),
}
# The Sail beside a unit's instructions, which the model reads with the Sail of the operations.
UNIT_INSTRUCTION_FILE = "instructions/instruction.sail"
# The Sail beside an instruction's instruction.yaml that acts on the execution of other instructions; the model reads
# it after the decode.
EXECUTION_FILE = "execution.sail"
# The hooks of instruction execution that an instruction's EXECUTION_FILE can declare as <hook>_<INSTRUCTION>, by the
# type of the value each takes. indirect_transfer follows a transfer of control to a target from a register or an EA
# operand; fetched follows the read of the record of a fetched instruction, before its decode.
EXECUTION_HOOKS = {"indirect_transfer": None, "fetched": "instruction_record"}
# The segment of a state record, as the Record Access section of the State Records chapter gives.
STATE_RECORD_SEGMENT = "DS"
# The attribute that puts a helper in a subsection of the Sail Helpers section.
HELPER = '$[sail_helper "{area}"]'

_IDENTIFIER = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
# A register declaration of a Sail file: its name and type.
_REGISTER = re.compile(r"^register\s+([A-Za-z_][A-Za-z0-9_]*)\s*:\s*(.+?)\s*(?:=.*)?$", re.M)


def beside(declaration: Entity, name: str) -> str:
    """The file name in the directory of a declaration's own file, relative to the spec root."""
    return str(PurePosixPath(declaration.source_file).with_name(name))


def form_function(instruction: Instruction, form: Form) -> str:
    """The Sail function that a form of the instruction calls: the one that the form names, else the instruction's."""
    return form.operation or instruction.identity


def instruction_functions(instruction: Instruction) -> list[str]:
    """The Sail functions that the forms of the instruction call, in form order."""
    return list(dict.fromkeys(form_function(instruction, form) for form in instruction.forms))


def sail_instructions(spec: IsaSpec, root: Path) -> list[Instruction]:
    """The instructions with an instruction.sail beside their declaration, in unit and collection order."""
    return [
        entity
        for entity in spec.registry
        if isinstance(entity, Instruction) and (root / beside(entity, INSTRUCTION_FILE)).is_file()
    ]


def declarations(spec: IsaSpec) -> str:
    """Types and state: registers, control registers, the privilege, value-table and event enumerations, stack record
    structs, the page table, the trigger slot, the operand widths and the CPUID results.
    """
    lines = ["// Generated from the declarations. Do not edit.", ""]
    constructors = _Constructors()
    lines += _registers(spec)
    for name, table in _tables(spec):
        lines += _enumeration(name, table, constructors)
    privileges = [f"PRIVILEGE_{privilege.name}" for privilege in Privilege]
    constructors.add("privilege", privileges)
    lines += [f"enum privilege = {{{', '.join(privileges)}}}", ""]
    events = [entity.identity for entity in spec.registry if isinstance(entity, Event)]
    constructors.add("isa/event", events)
    lines += [f"enum event = {{{', '.join(events)}}}", ""]
    lines += _event_declarations(spec, constructors)
    for record in _stack_records(spec):
        slots = ", ".join(f"{slot.name} : bits(64)" for slot in record.slots)
        lines += [f"struct {record.identity} = {{{slots}}}", ""]
    for entity in spec.registry:
        if isinstance(entity, PageTable):
            lines += _page_table(spec, entity, constructors)
        elif isinstance(entity, TriggerSlot):
            lines += _trigger_slot(entity, constructors)
    lines += _operand_width(spec)
    lines += cpuid.declarations(spec)
    lines += cpuid.extension_declarations(spec, lambda table: _table_type(spec, table))
    return "\n".join(lines)


def functions(spec: IsaSpec, root: Path) -> str:
    """The operand type and its read and write, the control-register write and read, the FLAGS writes, the stack
    record writes, reads and releases, the state record saves, reads and restores, and the warm reset of the registers.
    """
    lines = ["// Generated from the declarations. Do not edit.", ""]
    lines += _operands(spec, root)
    lines += _control_register_write(spec, root)
    lines += _control_register_read(spec, root)
    lines += _flags_writes(spec)
    lines += _event_hooks(spec, root)
    for record in _stack_records(spec):
        lines += _stack_record_write(record)
        lines += _stack_record_read(record)
    for entity in spec.registry:
        if isinstance(entity, StateRecord):
            lines += _state_record_save(spec, entity)
            lines += _state_record_restore(spec, entity)
    lines += _reset(spec, "warm")
    lines += _reset(spec, "cold")
    return "\n".join(lines)


def execution(spec: IsaSpec, root: Path) -> str:
    """The instruction execution functions <hook>(...) that call the function <hook>_<INSTRUCTION> of each instruction
    whose EXECUTION_FILE declares one, in registry order.
    """
    lines = ["// Generated from the declarations. Do not edit.", ""]
    for hook, takes in EXECUTION_HOOKS.items():
        names = [
            f"{hook}_{entity.identity}"
            for entity in spec.registry
            if isinstance(entity, Instruction)
            and f"{hook}_{entity.identity}" in _declared(root / beside(entity, EXECUTION_FILE))
        ]
        argument = "value" if takes else ""
        body = "{ " + "".join(f"{name}({argument}); " for name in names) + "() }"
        # Without a hook to call, the value is unused.
        parameter = "_" if takes and not names else argument
        if takes is None:
            lines.append(HELPER.format(area="Instructions"))
        lines += [f"val {hook} : {takes or 'unit'} -> unit", f"function {hook}({parameter}) = {body}", ""]
    return "\n".join(lines)


def model_state(texts: Iterable[str]) -> str:
    """struct model_state of every register that the Sail texts declare, save_model_state() and
    restore_model_state(state). The evaluation of the triggers of a trace unit (instructions/step.sail) executes
    the instruction once and then gives every register back its value.
    """
    registers = [found for text in texts for found in _REGISTER.findall(text)]
    return "\n".join(
        [
            "// Generated from the files of the model. Do not edit.",
            "",
            f"struct model_state = {{{', '.join(f'{name} : {kind}' for name, kind in registers)}}}",
            "",
            "val save_model_state : unit -> model_state",
            f"function save_model_state() = struct {{{', '.join(f'{name} = {name}' for name, _ in registers)}}}",
            "",
            "val restore_model_state : model_state -> unit",
            "function restore_model_state(state) = {",
            *(f"  {name} = state.{name};" for name, _ in registers),
            "  ()",
            "}",
            "",
        ]
    )


def execution_files(spec: IsaSpec, root: Path) -> list[str]:
    """Each instruction's own EXECUTION_FILE, relative to the spec root, in registry order."""
    return [
        beside(entity, EXECUTION_FILE)
        for entity in spec.registry
        if isinstance(entity, Instruction) and (root / beside(entity, EXECUTION_FILE)).is_file()
    ]


def group_files(spec: IsaSpec, root: Path) -> list[str]:
    """Each register group's own group.sail, relative to the spec root, in registry order."""
    return [
        beside(entity, GROUP_FILE)
        for entity in spec.registry
        if isinstance(entity, RegisterGroup) and (root / beside(entity, GROUP_FILE)).is_file()
    ]


def control_register_files(spec: IsaSpec, root: Path) -> list[str]:
    """Each control register's own control_register.sail, relative to the spec root, in registry order."""
    return [
        beside(entity, CONTROL_REGISTER_FILE)
        for entity in spec.registry
        if isinstance(entity, ControlRegister) and (root / beside(entity, CONTROL_REGISTER_FILE)).is_file()
    ]


class _Constructors:
    """Enumeration constructors share one name space in Sail; two tables may not give the same name."""

    def __init__(self) -> None:
        self.owners: dict[str, str] = {}

    def add(self, owner: str, names: Iterable[str]) -> None:
        for name in names:
            if not _IDENTIFIER.fullmatch(name):
                raise LoadError(f"{owner}: {name!r} is not a Sail identifier")
            if name in self.owners:
                raise LoadError(f"{owner}: Sail constructor {name} is also in {self.owners[name]}")
            self.owners[name] = owner


def _group(spec: IsaSpec, register: Register) -> RegisterGroup:
    group = spec.registry.get(register.path.rsplit("/", 1)[0])
    if not isinstance(group, RegisterGroup):
        raise LoadError(f"{register.path}: not in a register group")
    return group


def _group_bits(spec: IsaSpec, group: RegisterGroup) -> int:
    """The bits of a group's registers. A width rule gives the storage of the widest value the rule allows."""
    if isinstance(group.width, int):
        return group.width
    rule = spec.width_rules.get(group.width)
    if rule is None:
        raise LoadError(f"{group.path}: no engine gives the width rule {group.width}")
    return max(rule.bits(value) for value in rule.values)


def _width_type(spec: IsaSpec, group: RegisterGroup) -> tuple[list[str], str]:
    """The declarations a group's width needs and the bits type of its registers. A width rule's storage is the type
    <GROUP>_width.
    """
    if isinstance(group.width, int):
        return [], f"bits({group.width})"
    return [f"type {group.identity}_width : Int = {_group_bits(spec, group)}", ""], f"bits({group.identity}_width)"


def _registers(spec: IsaSpec) -> list[str]:
    lines: list[str] = []
    done: set[str] = set()
    for entity in spec.registry:
        if isinstance(entity, RegisterGroup):
            widths, storage = _width_type(spec, entity)
            lines += widths
            for register in entity.members:
                lines += _register(register, storage, done)
            lines.append("")
    for entity in spec.registry:
        if isinstance(entity, ControlRegister):
            lines += _register(entity, f"bits({ControlRegister.layout_bits})", done)
    return [*lines, ""]


def _value_type(declaration: FormattedLayoutMixin) -> str:
    """The bitfield type of a layout: <FORMAT>_value for a shared format, <REGISTER>_value for an own layout."""
    if declaration.format is not None:
        return f"{declaration.format.get().identity}_value"
    return f"{declaration.identity}_value"  # type: ignore[attr-defined]


def _register_type(declaration: Register | ControlRegister, storage: str) -> str:
    """The Sail type of a register: its bitfield type when it has a layout, else storage."""
    return storage if declaration.bit_layout.layout is None else _value_type(declaration)


def _register(declaration: Register | ControlRegister, storage: str, done: set[str]) -> list[str]:
    layout = declaration.bit_layout.layout
    value_type = _register_type(declaration, storage)
    lines = []
    if layout is not None and value_type not in done:
        done.add(value_type)
        fields = ", ".join(
            f"{field.name} : {run.msb}" if run.width == 1 else f"{field.name} : {run.msb} .. {run.lsb}"
            for letter, field in declaration.bit_layout.fields.labelled()
            for run in (layout.run(letter),)
        )
        lines.append(f"bitfield {value_type} : bits({layout.width}) = {{{fields}}}")
        lines.append(
            f"let {value_type}_reserved : bits({layout.width}) = 0x{layout.reserved_mask:0{layout.width // 4}X}"
        )
    lines.append(f"register {declaration.name} : {value_type}")
    return lines


def _tables(spec: IsaSpec) -> Iterator[tuple[str, ValueTable[Any]]]:
    """Every value table, named by its Sail type name."""
    for entity in spec.registry:
        if isinstance(entity, ValueTable):
            yield _table_type(spec, entity), entity


def _table_type(spec: IsaSpec, table: ValueTable[Any]) -> str:
    """A table of a unit is named by its identity. A table of another declaration (a register field's values, a size
    set, an instruction's constants) is named <that declaration's identity>_<the table's identity>.
    """
    parent = spec.registry.get(re.split(r"[/#](?=[^/#]*$)", table.path)[0])
    if parent is None or any(parent is unit for unit in spec.units):
        return table.identity
    return f"{parent.identity}_{table.identity}"


def _enumeration(name: str, table: ValueTable[Any], constructors: _Constructors) -> list[str]:
    """enum <name> and mapping <name>_bits. A row's name is unique only in its table and Sail constructors share one
    name space, so each constructor is <name>_<row name>.
    """
    members = [(f"{name}_{row.names()[0]}", row.value) for row in table.rows]
    constructors.add(table.path, [member for member, _ in members])
    pairs = ", ".join(f"{member} <-> 0b{value:0{table.width}b}" for member, value in members)
    return [
        f"enum {name} = {{{', '.join(member for member, _ in members)}}}",
        f"mapping {name}_bits : {name} <-> bits({table.width}) = {{{pairs}}}",
        "",
    ]


def _page_table(spec: IsaSpec, table: PageTable, constructors: _Constructors) -> list[str]:
    """For each descriptor, bitfield <TABLE>_<DESCRIPTOR> and its reserved bits <TABLE>_<DESCRIPTOR>_reserved. enum
    <TABLE>_LEVEL of the index fields, highest first, with the position and width of each index field and the level
    below it. The root level and the sign bit of each paging format, by its PTCR.TT value.
    """
    name = table.identity
    lines = []
    for descriptor in table.descriptors:
        lines += _layout_bitfield(f"{name}_{descriptor.identity}", descriptor)
    assert table.layout is not None
    runs = {field.name: table.layout.run(letter) for letter, field in table.fields.labelled()}
    indices = sorted(
        (field.name for field in table.fields if field.kind is LevelFieldKind.INDEX), key=lambda level: -runs[level].msb
    )
    level_type = f"{name}_LEVEL"
    members = [f"{level_type}_{level}" for level in indices]
    constructors.add(table.path, members)
    below = [f"{member} => Some({lower})," for member, lower in zip(members, members[1:], strict=False)]
    lines += [
        f"enum {level_type} = {{{', '.join(members)}}}",
        "",
        f"val {name}_index_lsb : {level_type} -> int",
        f"function {name}_index_lsb(level) = match level {{",
        *(f"  {member} => {runs[level].lsb}," for member, level in zip(members, indices, strict=True)),
        "}",
        "",
        f"val {name}_index_bits : {level_type} -> int",
        f"function {name}_index_bits(level) = match level {{",
        *(f"  {member} => {runs[level].width}," for member, level in zip(members, indices, strict=True)),
        "}",
        "",
        f"val {name}_level_below : {level_type} -> option({level_type})",
        f"function {name}_level_below(level) = match level {{",
        *(f"  {line}" for line in below),
        f"  {members[-1]} => None(),",
        "}",
        "",
    ]
    formats = []
    for paging in table.formats:
        row = paging.selector.get()
        owner = spec.registry.get(row.path.split("#")[0])
        assert isinstance(owner, ValueTable)
        formats.append((f"{_table_type(spec, owner)}_{row.names()[0]}", paging, _table_type(spec, owner)))
    selector_type = formats[0][2]
    lines += [
        f"val {name}_root : {selector_type} -> {level_type}",
        f"function {name}_root(format) = match format {{",
        *(f"  {member} => {level_type}_{paging.root.name}," for member, paging, _ in formats),
        "}",
        "",
        f"val {name}_sign_bit : {selector_type} -> int",
        f"function {name}_sign_bit(format) = match format {{",
        *(f"  {member} => {table.sign_bit(paging)}," for member, paging, _ in formats),
        "}",
        "",
    ]
    return lines


def _trigger_slot(slot: TriggerSlot, constructors: _Constructors) -> list[str]:
    """bitfield <SLOT>_<WORD> and its reserved bits for each word with a layout; struct <SLOT> of the words, the zero
    slot <SLOT>_zero and enum <SLOT>_WORD of the words, in bank order; the word of a bank, or None for a bank of no
    word; the value of a word of a slot, and the slot with a word replaced by a value.
    """
    name = slot.identity
    words = sorted(slot.words, key=lambda word: word.bank)
    lines: list[str] = []
    types = {}
    for word in words:
        if word.layout is None:
            types[word.identity] = f"bits({WORD_BITS})"
            continue
        types[word.identity] = f"{name}_{word.identity}"
        lines += _layout_bitfield(types[word.identity], word)
    members = {word.identity: f"{name}_WORD_{word.identity}" for word in words}
    constructors.add(slot.path, members.values())

    def bits(word: str) -> str:
        return f"slot.{word}" if types[word].startswith("bits(") else f"slot.{word}.bits"

    def typed(word: str) -> str:
        return "value" if types[word].startswith("bits(") else f"Mk_{types[word]}(value)"

    def zero(word: str) -> str:
        return (
            f"sail_zeros({WORD_BITS})"
            if types[word].startswith("bits(")
            else f"Mk_{types[word]}(sail_zeros({WORD_BITS}))"
        )

    return [
        *lines,
        f"struct {name} = {{{', '.join(f'{word} : {kind}' for word, kind in types.items())}}}",
        "",
        f"let {name}_zero : {name} = struct {{{', '.join(f'{word} = {zero(word)}' for word in types)}}}",
        "",
        f"enum {name}_WORD = {{{', '.join(members.values())}}}",
        "",
        f"val {name}_word_of_bank : int -> option({name}_WORD)",
        f"function {name}_word_of_bank(bank) = match bank {{",
        *(f"  {word.bank} => Some({members[word.identity]})," for word in words),
        "  _ => None(),",
        "}",
        "",
        f"val {name}_word_value : ({name}, {name}_WORD) -> bits({WORD_BITS})",
        f"function {name}_word_value(slot, word) = match word {{",
        *(f"  {member} => {bits(word)}," for word, member in members.items()),
        "}",
        "",
        f"val {name}_with_word : ({name}, {name}_WORD, bits({WORD_BITS})) -> {name}",
        f"function {name}_with_word(slot, word, value) = match word {{",
        *(f"  {member} => {{slot with {word} = {typed(word)}}}," for word, member in members.items()),
        "}",
        "",
    ]


def _layout_bitfield(name: str, declaration: Any) -> list[str]:
    """bitfield <name> of a 64-bit layout and its reserved bits <name>_reserved."""
    layout = declaration.layout
    assert layout is not None
    fields = ", ".join(
        f"{field.name} : {run.msb}" if run.width == 1 else f"{field.name} : {run.msb} .. {run.lsb}"
        for letter, field in declaration.fields.labelled()
        for run in (layout.run(letter),)
    )
    return [
        f"bitfield {name} : bits({layout.width}) = {{{fields}}}",
        f"let {name}_reserved : bits({layout.width}) = 0x{layout.reserved_mask:016X}",
        "",
    ]


def _event_declarations(spec: IsaSpec, constructors: _Constructors) -> list[str]:
    """The event frame and what selects its content (U-142 to U-145):
    - bitfield <FRAME>_<SLOT> of each packed header slot, struct <FRAME> of the header slots, <FRAME>_slots (the slots
      from the lowest address) and <FRAME>_of_bits (the header from its bytes);
    - struct <FRAME>_payload of the payload slots, enum frame_type with each frame type's code, frame size and payload
      slots from the lowest address, with the zero slots that round the payload, and the frame type of a code and a
      frame size;
    - enum saved_pc_kind, and the event code, frame type and saved PC of each event;
    - enum event_class with the code and frame type of each class whose source supplies the selector;
    - bitfield <ERROR_CODE> of each error-code layout.
    """
    (frame,) = [entity for entity in spec.registry if isinstance(entity, EventFrame)]
    name = frame.identity
    placed, header_bytes = frame.layout()
    if any(place.size != 8 for place in placed):
        raise LoadError(f"{frame.path}: a header slot is not 8 bytes")
    units = [unit.name for unit in frame.units]
    lines: list[str] = []
    for slot in frame.slots:
        if isinstance(slot, FramePackedSlot):
            lines += _layout_bitfield(f"{name}_{slot.name}", slot)
    width = 64 * len(units)
    lines += [
        f"struct {name} = {{{', '.join(f'{unit} : bits(64)' for unit in units)}}}",
        "",
        f"val {name}_slots : {name} -> list(bits(64))",
        f"function {name}_slots(header) = [|{', '.join(f'header.{unit}' for unit in units)}|]",
        "",
        f"val {name}_of_bits : bits({width}) -> {name}",
        f"function {name}_of_bits(value) = struct {{",
        *(f"  {unit} = value[{64 * index + 63} .. {64 * index}]," for index, unit in enumerate(units)),
        "}",
        "",
    ]
    payload = [slot.name for slot in frame.payload_slots]
    frame_types = [entity for entity in spec.registry if isinstance(entity, FrameType)]
    members = [f"FRAME_TYPE_{frame_type.identity}" for frame_type in frame_types]
    constructors.add("isa/event/frame_types", members)
    code_bits = frame.meta_field_width("frame_type")
    size_bits = frame.meta_field_width("frame_size")

    def slots(frame_type: FrameType) -> str:
        named = [f"payload.{slot.get().name}" for slot in frame_type.payload_slots]
        zeros = ["sail_zeros(64)"] * ((frame_type.allocated_bytes - frame_type.payload_bytes) // 8)
        return f"[|{', '.join([*named, *zeros])}|]"

    lines += [
        f"struct {name}_payload = {{{', '.join(f'{slot} : bits(64)' for slot in payload)}}}",
        "",
        f"enum frame_type = {{{', '.join(members)}}}",
        "",
        f"val frame_type_code : frame_type -> bits({code_bits})",
        "function frame_type_code(frame) = match frame {",
        *(f"  {member} => 0b{t.code:0{code_bits}b}," for member, t in zip(members, frame_types, strict=True)),
        "}",
        "",
        f"val frame_type_size : frame_type -> bits({size_bits})",
        "function frame_type_size(frame) = match frame {",
        *(
            f"  {member} => 0b{t.frame_size(header_bytes):0{size_bits}b},"
            for member, t in zip(members, frame_types, strict=True)
        ),
        "}",
        "",
        f"val frame_type_of : (bits({code_bits}), bits({size_bits})) -> option(frame_type)",
        "function frame_type_of(code, size) = match (code, size) {",
        *(
            f"  (0b{t.code:0{code_bits}b}, 0b{t.frame_size(header_bytes):0{size_bits}b}) => Some({member}),"
            for member, t in zip(members, frame_types, strict=True)
        ),
        "  _ => None(),",
        "}",
        "",
        f"val frame_type_payload : (frame_type, {name}_payload) -> list(bits(64))",
        "function frame_type_payload(frame, payload) = match frame {",
        *(f"  {member} => {slots(t)}," for member, t in zip(members, frame_types, strict=True)),
        "}",
        "",
    ]
    kinds = [f"SAVED_PC_{kind.name}" for kind in SavedPc]
    constructors.add("isa/event saved_pc", kinds)
    events = [
        (event_class, event)
        for event_class in spec.registry
        if isinstance(event_class, EventClass)
        for event in event_class.events
    ]
    frame_member = {frame_type.path: member for frame_type, member in zip(frame_types, members, strict=True)}
    lines += [
        f"enum saved_pc_kind = {{{', '.join(kinds)}}}",
        "",
        "val event_code : event -> bits(32)",
        "function event_code(raised) = match raised {",
        *(f"  {event.identity} => 0x{event_class.code(event):08X}," for event_class, event in events),
        "}",
        "",
        "val event_frame_type : event -> frame_type",
        "function event_frame_type(raised) = match raised {",
        *(f"  {event.identity} => {frame_member[event.frame_type.path]}," for _, event in events),
        "}",
        "",
        "val event_saved_pc : event -> saved_pc_kind",
        "function event_saved_pc(raised) = match raised {",
        *(f"  {event.identity} => SAVED_PC_{SavedPc(event.saved_pc).name}," for _, event in events),
        "}",
        "",
    ]
    sourced = [entity for entity in spec.registry if isinstance(entity, EventClass) and entity.frame_type is not None]
    classes = [f"EVENT_CLASS_{event_class.identity}" for event_class in sourced]
    constructors.add("isa/event/classes", classes)
    lines += [
        f"enum event_class = {{{', '.join(classes)}}}",
        "",
        "val class_event_code : (event_class, bits(24)) -> bits(32)",
        "function class_event_code(source, selector) = match source {",
        *(f"  {member} => 0x{c.value:02X} @ selector," for member, c in zip(classes, sourced, strict=True)),
        "}",
        "",
        "val class_frame_type : event_class -> frame_type",
        "function class_frame_type(source) = match source {",
        *(
            f"  {member} => {frame_member[c.frame_type.path]},"  # type: ignore[union-attr]
            for member, c in zip(classes, sourced, strict=True)
        ),
        "}",
        "",
    ]
    for entity in spec.registry:
        if isinstance(entity, ErrorCode):
            lines += _layout_bitfield(entity.identity, entity)
    return lines


def _stack_records(spec: IsaSpec) -> list[StackRecord]:
    return [entity for entity in spec.registry if isinstance(entity, StackRecord)]


def _operand_groups(spec: IsaSpec) -> list[RegisterGroup]:
    """The register groups that the operands of the instructions select from: the groups of group operands and of the
    registers that fixed operands name, in registry order.
    """
    used: set[str] = set()
    for entity in spec.registry:
        if isinstance(entity, Instruction):
            for form in entity.forms:
                for operand in form.operands():
                    if isinstance(operand, GroupOperand):
                        used.add(operand.group.get().path)
                    elif isinstance(operand, FixedRegisterOperand):
                        used.add(_group(spec, operand.target.get()).path)
    return [entity for entity in spec.registry if isinstance(entity, RegisterGroup) and entity.path in used]


def updated_group(spec: IsaSpec) -> RegisterGroup:
    """The register group whose registers an EA autoupdate changes: the group of the base and index fields of the EA
    forms.
    """
    for profile in spec.registry:
        if isinstance(profile, EaProfile):
            for form in profile.all_forms:
                for field in form.register_fields().values():
                    if field.name in ("base", "index"):
                        return field.group.get()
    raise LoadError("no EA form selects a base or index register")


def _pair_groups(spec: IsaSpec) -> list[RegisterGroup]:
    """The register groups that a register pair operand selects from, in registry order."""
    used = {
        operand.group.get().path
        for entity in spec.registry
        if isinstance(entity, Instruction)
        for form in entity.forms
        for operand in form.operands()
        if isinstance(operand, RegisterPairOperand)
    }
    return [entity for entity in spec.registry if isinstance(entity, RegisterGroup) and entity.path in used]


def _group_type(spec: IsaSpec, group: RegisterGroup) -> str:
    """The one Sail type of a group's registers, which an operand of the group holds a reference to."""
    storage = _width_type(spec, group)[1]
    found = {_register_type(register, storage) for register in group.members}
    if len(found) != 1:
        raise LoadError(f"{group.path}: an operand selects from it, but its registers have the types {sorted(found)}")
    return found.pop()


def _operand_width(spec: IsaSpec) -> list[str]:
    """operand_width('n): the widths of an operand, in bits: every size, the bits of each register group, every width
    that the width rule of a group gives when an instruction executes, and twice the bits of each group that a register
    pair operand selects from. Every group counts, so the Sail of a unit can read an operand of its group whether or
    not an instruction of the model selects from it.
    """
    widths = {entity.bytes * 8 for entity in spec.registry if isinstance(entity, Size)}
    widths |= {_group_bits(spec, group) for group in spec.registry if isinstance(group, RegisterGroup)}
    for group in spec.registry:
        if isinstance(group, RegisterGroup) and isinstance(group.width, str) and group.width in spec.width_rules:
            rule = spec.width_rules[group.width]
            widths |= {rule.bits(value) for value in rule.values}
    widths |= {2 * _group_bits(spec, group) for group in _pair_groups(spec)}
    return [f"type operand_width('n : Int) -> Bool = 'n in {{{', '.join(map(str, sorted(widths)))}}}", ""]


def _operands(spec: IsaSpec, root: Path) -> list[str]:
    """union operand('n): a register of a group that an operand selects from, a register pair of a group that a pair
    operand selects from, a memory location, an immediate value or the displacement of a relative target,
    sign-extended to 64 bits. A read gives the low 'n bits of the register's value and a write gives the register the
    value, zero-extended or truncated to the register's width. A pair's value has its first register in the low half
    and its second in the high half, and a write gives both registers together. write_sign_extended sign-extends the
    value where write zero-extends it, as the Data in Registers section of the Data Formats chapter gives.
    A register or a pair of the group that an EA autoupdate changes also has a variant <GROUP>_BEFORE_UPDATE or
    <GROUP>_PAIR_BEFORE_UPDATE with the value that the operand evaluation read before a later autoupdate, as the
    Operand Evaluation section of the Effective Address chapter gives: a read gives that value and a write writes the
    register.
    """
    updated = updated_group(spec).path
    variants, reads = [], []
    for group in _operand_groups(spec):
        held = _group_type(spec, group)
        variants.append(f"  {group.identity} : register({held}),")
        value = "*selected" if held.startswith("bits(") else "(*selected).bits"
        reads.append(f"  {group.identity}(selected) => sail_mask(width, {value}),")
        if group.path == updated:
            variants.append(f"  {group.identity}_BEFORE_UPDATE : (register({held}), bits({_group_bits(spec, group)})),")
            reads.append(f"  {group.identity}_BEFORE_UPDATE((_, before)) => sail_mask(width, before),")
    for group in _pair_groups(spec):
        held = _group_type(spec, group)
        first, second = ("*first", "*second") if held.startswith("bits(") else ("(*first).bits", "(*second).bits")
        variants.append(f"  {group.identity}_PAIR : (register({held}), register({held})),")
        reads.append(f"  {group.identity}_PAIR((first, second)) => sail_mask(width, {second} @ {first}),")
        if group.path == updated:
            bits = 2 * _group_bits(spec, group)
            variants.append(
                f"  {group.identity}_PAIR_BEFORE_UPDATE : (register({held}), register({held}), bits({bits})),"
            )
            reads.append(f"  {group.identity}_PAIR_BEFORE_UPDATE((_, _, before)) => sail_mask(width, before),")
    zero = _write_arms(spec, root, lambda width: f"sail_mask({width}, value)")
    sign = _write_arms(spec, root, lambda width: f"get_slice_int({width}, signed(value), 0)")
    return [
        "union operand('n : Int) = {",
        *variants,
        "  Memory : address,",
        "  Immediate : bits('n),",
        f"  Relative : bits({RELATIVE_BITS}),",
        "}",
        "",
        HELPER.format(area="Operands"),
        "val read : forall 'n, operand_width('n). (implicit('n), operand('n)) -> bits('n)",
        "// A body adds the displacement of a relative target to PC; it never reads the operand.",
        "function read(width, source) = $[complete] match source {",
        *reads,
        "  Memory(location) => read_memory(location),",
        "  Immediate(value) => value,",
        "}",
        "",
        HELPER.format(area="Operands"),
        "val read_for_update : forall 'n, operand_width('n). (implicit('n), operand('n)) -> bits('n)",
        "// The read of an operand that the instruction also writes. MMIO does not allow it for a memory operand.",
        "function read_for_update(width, source) = match source {",
        "  Memory(location) => read_memory_without_mmio(location),",
        "  _ => read(source),",
        "}",
        "",
        HELPER.format(area="Operands"),
        "val write : forall 'n, operand_width('n). (operand('n), bits('n)) -> unit",
        "// A form never writes an immediate: every EA destination excludes the immediate forms.",
        "function write(destination, value) = $[complete] match destination {",
        *zero,
        "  Memory(location) => write_memory(location, value),",
        "}",
        "",
        HELPER.format(area="Operands"),
        "val write_sign_extended : forall 'n, operand_width('n). (operand('n), bits('n)) -> unit",
        "// A write to memory has no extension.",
        "function write_sign_extended(destination, value) = $[complete] match destination {",
        *sign,
        "  Memory(location) => write_memory(location, value),",
        "}",
        "",
    ]


def _write_arms(spec: IsaSpec, root: Path, extended: Callable[[str], str]) -> list[str]:
    """The arms of a write of value to each register and register pair operand: extended(width) gives value extended
    to width bits. A write to a group whose GROUP_FILE declares written_<GROUP> then calls it. A write to a
    <GROUP>_BEFORE_UPDATE or <GROUP>_PAIR_BEFORE_UPDATE operand writes its register as the plain variant does.
    """
    updated = updated_group(spec).identity
    return [
        arm for plain in _plain_write_arms(spec, root, extended) for arm in (plain, *_before_update_arm(plain, updated))
    ]


def _before_update_arm(arm: str, group: str) -> list[str]:
    """The arm of the <GROUP>_BEFORE_UPDATE or <GROUP>_PAIR_BEFORE_UPDATE variant of a plain write arm of group."""
    for plain, variant in (
        (f"  {group}(selected) =>", f"  {group}_BEFORE_UPDATE((selected, _)) =>"),
        (f"  {group}_PAIR((first, second)) =>", f"  {group}_PAIR_BEFORE_UPDATE((first, second, _)) =>"),
    ):
        if arm.startswith(plain):
            return [variant + arm[len(plain) :]]
    return []


def _plain_write_arms(spec: IsaSpec, root: Path, extended: Callable[[str], str]) -> list[str]:
    """The arms of a write to each register and register pair operand, as _write_arms gives them."""
    arms = []
    for group in _operand_groups(spec):
        held = _group_type(spec, group)
        written = f"written_{group.identity}"
        if held.startswith("bits("):
            stored = extended("length(*selected)")
        else:
            stored = f"Mk_{held}({extended('length((*selected).bits)')})"
        if written in _declared(root / beside(group, GROUP_FILE)):
            arms.append(f"  {group.identity}(selected) => {{ (*selected) = {stored}; {written}() }},")
        else:
            arms.append(f"  {group.identity}(selected) => (*selected) = {stored},")
    for group in _pair_groups(spec):
        held, bits = _group_type(spec, group), _group_bits(spec, group)
        written = f"written_{group.identity}"
        notify = f"; {written}()" if written in _declared(root / beside(group, GROUP_FILE)) else ""
        low, high = f"pair[{bits - 1} .. 0]", f"pair[{2 * bits - 1} .. {bits}]"
        if not held.startswith("bits("):
            low, high = f"Mk_{held}({low})", f"Mk_{held}({high})"
        arms.append(
            f"  {group.identity}_PAIR((first, second)) => {{ let pair = {extended(str(2 * bits))};"
            f" (*first) = {low}; (*second) = {high}{notify} }},"
        )
    return arms


def _control_register_write(spec: IsaSpec, root: Path) -> list[str]:
    """write_<NAME>(value) for each control register: a reserved bit that is not 0 raises RESERVED_CONTROL_BITS, a field
    value outside the field's value table raises INVALID_CONTROL_VALUE and validate_<NAME> raises the events of the
    other conditions. Then commit_<NAME>, or else the register, takes the value.
    write_control_register(selector, value), in the order of WRCR: an unassigned selector, a read-only register, or a
    register that writable_<NAME> gives as not writable, raises INVALID_CONTROL_SELECTOR. Then write_<NAME> of the
    register. A read-only register has no write_<NAME>, and no hook of the write beside it.
    """
    lines, arms = [], []
    for entity in spec.registry:
        if not isinstance(entity, ControlRegister):
            continue
        hooks = _control_register_hooks(root, entity)
        if entity.access == "read_only":
            written = sorted(hooks - {f"read_{entity.name}"})
            if written:
                raise LoadError(f"{entity.path}: a read-only control register declares {', '.join(written)}")
            arms.append(f"  0x{entity.selector:04X} => raise_event(INVALID_CONTROL_SELECTOR),")
            continue
        body = []
        layout = entity.bit_layout.layout
        if layout is not None and layout.reserved_mask:
            reserved = f"(value & 0x{layout.reserved_mask:016X}) != sail_zeros(64)"
            body.append(f"  if {reserved} then raise_event(RESERVED_CONTROL_BITS);")
        tabled = [(letter, field) for letter, field in entity.bit_layout.fields.labelled() if field.values is not None]
        for letter, field in tabled:
            run = layout.run(letter)  # type: ignore[union-attr]
            allowed = "".join(f"0b{row.value:0{run.width}b} => (), " for row in field.values.get().rows)
            arm = "_ => raise_event(INVALID_CONTROL_VALUE)"
            body.append(f"  match value[{run.msb} .. {run.lsb}] {{ {allowed}{arm} }};")
        if f"validate_{entity.name}" in hooks:
            body.append(f"  validate_{entity.name}(value);")
        if f"commit_{entity.name}" in hooks:
            body.append(f"  commit_{entity.name}(value)")
        elif layout is not None:
            body.append(f"  {entity.name} = Mk_{_value_type(entity)}(value)")
        else:
            body.append(f"  {entity.name} = value")
        lines += [
            HELPER.format(area="Control Registers"),
            f"val write_{entity.name} : bits(64) -> unit",
            f"function write_{entity.name}(value) = {{",
            *body,
            "}",
            "",
        ]
        check = []
        if f"writable_{entity.name}" in hooks:
            check = [f"    if not(writable_{entity.name}()) then raise_event(INVALID_CONTROL_SELECTOR);"]
        arms += [f"  0x{entity.selector:04X} => {{", *check, f"    write_{entity.name}(value)", "  },"]
    return [
        *lines,
        HELPER.format(area="Control Registers"),
        "val write_control_register : (bits(16), bits(64)) -> unit",
        "function write_control_register(selector, value) = match selector {",
        *arms,
        "  _ => raise_event(INVALID_CONTROL_SELECTOR),",
        "}",
        "",
    ]


def _control_register_read(spec: IsaSpec, root: Path) -> list[str]:
    """read_control_register(selector): an unassigned selector raises INVALID_CONTROL_SELECTOR. Otherwise the value is
    read_<NAME>(), or else the register, with each reserved bit 0.
    """
    arms = []
    for entity in spec.registry:
        if not isinstance(entity, ControlRegister):
            continue
        layout = entity.bit_layout.layout
        if f"read_{entity.name}" in _control_register_hooks(root, entity):
            value = f"read_{entity.name}()"
        else:
            value = f"{entity.name}.bits" if layout is not None else entity.name
        if layout is not None and layout.reserved_mask:
            value = f"{value} & 0x{~layout.reserved_mask & (1 << 64) - 1:016X}"
        arms.append(f"  0x{entity.selector:04X} => {value},")
    return [
        HELPER.format(area="Control Registers"),
        "val read_control_register : bits(16) -> bits(64)",
        "function read_control_register(selector) = match selector {",
        *arms,
        "  _ => raise_event(INVALID_CONTROL_SELECTOR),",
        "}",
        "",
    ]


def _control_register_hooks(root: Path, register: ControlRegister) -> set[str]:
    """The functions of the control-register write that the Sail beside the register declares."""
    names = {f"{hook}_{register.name}" for hook in ("writable", "validate", "commit", "read")}
    return _declared(root / beside(register, CONTROL_REGISTER_FILE)) & names


def _declared(file: Path) -> set[str]:
    """The names that the val lines of a Sail file declare; none when the file does not exist."""
    if not file.is_file():
        return set()
    return set(re.findall(r"^val\s+([A-Za-z_][A-Za-z0-9_]*)\b", file.read_text(), re.M))


def _event_hooks(spec: IsaSpec, root: Path) -> list[str]:
    """The event entry and return functions that call the function <hook>_<UNIT> of each unit whose EVENT_FILE
    declares one, in unit order. A value hook takes the value that the hook of the unit before it gives.
    """
    lines = []
    for hook, (takes, gives) in EVENT_HOOKS.items():
        names = [
            f"{hook}_{unit.identity}"
            for unit in spec.units
            if f"{hook}_{unit.identity}" in _declared(root / unit.root / EVENT_FILE)
        ]
        argument = "value" if takes else ""
        if gives:
            body = "value"
            for name in names:
                body = f"{name}({body})"
        else:
            body = "{ " + "".join(f"{name}({argument}); " for name in names) + "() }"
        signature = f"{'bits(64)' if takes else 'unit'} -> {'bits(64)' if gives else 'unit'}"
        parameter = "_" if takes and not gives and not names else argument
        lines += [f"val event_{hook} : {signature}", f"function event_{hook}({parameter}) = {body}", ""]
    return lines


def _flags_writes(spec: IsaSpec) -> list[str]:
    """write_flags_<INSTRUCTION>(...) for each instruction that writes FLAGS: each zero or one field takes 0 or 1, each
    copied field takes the field of the same name of the first argument, a value of the FLAGS layout, and each computed
    field takes its argument, in the order of the fields.
    """
    (flags,) = [
        entity for entity in spec.registry if isinstance(entity, Register) and entity.role is RegisterRole.FLAGS
    ]
    fixed = {FlagEffect.ZERO: "0b0", FlagEffect.ONE: "0b1"}
    layout = flags.bit_layout.layout
    assert layout is not None
    runs = {field.name: layout.run(letter) for letter, field in flags.bit_layout.fields.labelled()}
    lines = []
    for entity in spec.registry:
        if not isinstance(entity, Instruction) or not entity.flags.writes:
            continue
        computed = [field for field, effect in entity.flags.write.items() if effect is FlagEffect.COMPUTED]
        copied = any(effect is FlagEffect.COPIED for effect in entity.flags.write.values())
        parameters = ["value"] * copied + [field.lower() for field in computed]
        values = {
            FlagEffect.COPIED: lambda field: f"value[{runs[field].msb} .. {runs[field].lsb}]",
            FlagEffect.COMPUTED: lambda field: field.lower(),
        }
        sets = [
            f"  {flags.name}[{field}] = {values[effect](field) if effect in values else fixed[effect]};"
            for field, effect in entity.flags.write.items()
        ]
        argument = ", ".join([f"bits({layout.width})"] * copied + ["bits(1)"] * len(computed)) or "unit"
        lines += [
            HELPER.format(area="Flags"),
            f"val write_flags_{entity.identity} : {f'({argument})' if len(parameters) > 1 else argument} -> unit",
            f"function write_flags_{entity.identity}({', '.join(parameters)}) = {{",
            *sets,
            "}",
            "",
        ]
    return lines


def _stack_record_write(record: StackRecord) -> list[str]:
    """write_<RECORD>(record): the slots in record order, the first at the lowest address, through write_stack."""
    slots = ", ".join(f"record.{slot.name}" for slot in record.slots)
    return [
        HELPER.format(area="Stack Memory"),
        f"val write_{record.identity} : {record.identity} -> unit",
        f"function write_{record.identity}(record) = write_stack([{slots}])",
        "",
    ]


def _stack_record_read(record: StackRecord) -> list[str]:
    """read_<RECORD>(): the slots from SP in record order through read_stack, SP unchanged; release_<RECORD>(): SP plus
    the record's bytes.
    """
    count = len(record.slots)
    slots = ", ".join(f"{slot.name} = slots[{count - 1 - index}]" for index, slot in enumerate(record.slots))
    return [
        HELPER.format(area="Stack Memory"),
        f"val read_{record.identity} : unit -> {record.identity}",
        f"function read_{record.identity}() = {{",
        f"  let slots = read_stack({count});",
        f"  struct {{{slots}}}",
        "}",
        "",
        HELPER.format(area="Stack Memory"),
        f"val release_{record.identity} : unit -> unit",
        f"function release_{record.identity}() = release_stack({8 * count})",
        "",
    ]


def _record_rule(spec: IsaSpec, record: StateRecord) -> WidthRule | None:
    """The width rule of the registers of a record that have one, or None when every register has a fixed width. The
    record's layout follows the implementation value that the rule reads, so all such registers share one value.
    """
    names = {
        group.width
        for slot in record.slots
        if isinstance(slot, RegisterSlot)
        for register in slot.expand(spec.registry)
        if isinstance((group := _group(spec, register)).width, str)
    }
    rules = [spec.width_rules[name] for name in sorted(names)]
    if len({rule.sail_value() for rule in rules}) > 1:
        raise LoadError(f"{record.path}: its width rules read different implementation values")
    return rules[0] if rules else None


def _record_presence(record: StateRecord) -> dict[str, tuple[str, int, int]]:
    """For each slot unit that a presence field names: the struct member of that field, the unit's bit in it and the
    initial value of the unit's register.
    """
    names = [unit.name for unit in record.units]
    found = {}
    for slot in record.slots:
        if isinstance(slot, RegisterSlot):
            continue
        for _, field in slot.fields.labelled():
            if isinstance(field, PresenceField):
                spanned = names[names.index(field.slots.start) : names.index(field.slots.end) + 1]
                found.update(
                    {name: (f"{slot.name}_{field.name}", bit, field.initial) for bit, name in enumerate(spanned)}
                )
    return found


def _by_value(rule: WidthRule | None, body: Callable[[int], list[str]]) -> list[str]:
    """The lines of body for the implementation value that rule reads when the model runs, or body(0) without a rule."""
    if rule is None:
        return body(0)
    values = list(rule.values)
    lines = []
    for index, value in enumerate(values):
        test = f"if {rule.sail_value()} == {value} then {{"
        head = test if index == 0 else "} else {" if index == len(values) - 1 else f"}} else {test}"
        lines += [f"  {head}", *(f"  {line}" for line in body(value))]
    return [*lines, "  }"]


def _state_record_save(spec: IsaSpec, record: StateRecord) -> list[str]:
    """save_<UNIT>_<RECORD>(offset): the record at offset in the segment of state records, as the Record Access section
    of the State Records chapter gives: the checks of every byte, aligned to the record, then the write of each slot
    from the lowest address. A register slot holds its register zero-extended, a packed slot the value of the register
    of each value field, and padding and reserved bits are 0. A record with a presence bitmap also takes present, the
    value of every presence bit (Presence Bitmap section). A record with registers of a width rule has the layout of the
    implementation value that the rule reads.
    """
    owner = spec.registry.get(spec.registry.origin(record.path))
    assert owner is not None
    name = f"save_{owner.identity}_{record.identity}"
    rule = _record_rule(spec, record)
    presence = _record_presence(record)

    def body(value: int) -> list[str]:
        placed, size = record.layout(value)
        places = iter(placed)
        writes = []
        for slot in record.slots:
            if isinstance(slot, RegisterSlot):
                for register in slot.expand(spec.registry):
                    place = next(places)
                    group = _group(spec, register)
                    held = _bits_of(register, _width_type(spec, group)[1])
                    if not isinstance(group.width, int):
                        held = f"{held}[{spec.width_rules[group.width].bits(value) - 1} .. 0]"
                    low = 8 * place.offset
                    writes.append(
                        f"  value[{low + 8 * place.size - 1} .. {low}] = sail_zero_extend({held}, {8 * place.size});"
                    )
                continue
            place = next(places)
            pattern = slot.bit_patterns()[0]
            low = 8 * place.offset
            for letter, field in slot.fields.labelled():
                run = pattern.run(letter)
                bits = f"value[{low + run.msb} .. {low + run.lsb}]"
                if isinstance(field, PresenceField):
                    writes.append(f"  {bits} = if present then sail_ones({run.width}) else sail_zeros({run.width});")
                    continue
                state = field.state.get()
                held = _bits_of(state, _width_type(spec, _group(spec, state))[1])
                writes.append(f"  {bits} = sail_zero_extend({held}, {run.width});")
        return [
            f"  let location : address = implicit_location(ref {STATE_RECORD_SEGMENT}, offset);",
            f"  let translations = translate_aligned(location, {size}, {record.align}, ACCESS_STORE, user_domain());",
            f"  var value : bits({8 * size}) = sail_zeros({8 * size});",
            *writes,
            f"  physical_write({size}, translations, value)",
        ]

    takes, parameters = ("(bits(64), bool)", "offset, present") if presence else ("bits(64)", "offset")
    return [
        HELPER.format(area="State Records"),
        f"val {name} : {takes} -> unit",
        f"function {name}({parameters}) = {{",
        *_by_value(rule, body),
        "}",
        "",
    ]


def _bits_of(declaration: Register | ControlRegister, storage: str) -> str:
    """The bits of a register's value: the register itself, or the bits of its bitfield."""
    return declaration.name if _register_type(declaration, storage).startswith("bits(") else f"{declaration.name}.bits"


def _typed(declaration: Register | ControlRegister, storage: str, value: str) -> str:
    """value, a bit string as wide as the register, as a value of the register's type."""
    kind = _register_type(declaration, storage)
    return value if kind.startswith("bits(") else f"Mk_{kind}({value})"


def _state_record_restore(spec: IsaSpec, record: StateRecord) -> list[str]:
    """struct <UNIT>_<RECORD> of the state that the record holds: a member for each register of a register slot and for
    each value field of a packed slot, named by the register or the field, of the register's type, and a member for
    each presence field, named <SLOT>_<FIELD>.
    read_<UNIT>_<RECORD>(offset): the record at offset in the segment of state records, as the Record Access section of
    the State Records chapter gives: the checks of every byte, aligned to the record, then the read; padding, a
    reserved bit of a slot or a reserved bit of a register that a slot holds that is not 0 raises
    RESERVED_CONTROL_BITS. A unit whose presence bit is clear is not read, and its
    register takes the initial value that the presence field gives (Presence Bitmap section).
    restore_<UNIT>_<RECORD>(state): each register takes its member. A register of a group with a width rule takes it
    last, with 0 in the bits above the width that the rule gives after the other writes, as every write of such a
    register does. The FLAGS write of the instruction writes the FLAGS register (write_flags_<INSTRUCTION>), and the
    body writes the hidden state that records a modified owner, so the restore writes neither.
    """
    owner = spec.registry.get(spec.registry.origin(record.path))
    assert owner is not None
    name = f"{owner.identity}_{record.identity}"
    rule = _record_rule(spec, record)
    presence = _record_presence(record)
    members, writes, ruled = [], [], []
    for slot in record.slots:
        if isinstance(slot, RegisterSlot):
            for register in slot.expand(spec.registry):
                group = _group(spec, register)
                storage = _width_type(spec, group)[1]
                members.append(f"{register.name} : {_register_type(register, storage)}")
                if isinstance(group.width, str):
                    bits = spec.width_rules[group.width].sail_bits()
                    ruled.append(f"  {register.name} = state.{register.name} & slice_mask(0, {bits});")
                elif register.role is not RegisterRole.FLAGS:
                    writes.append(f"  {register.name} = state.{register.name};")
            continue
        pattern = slot.bit_patterns()[0]
        for letter, field in slot.fields.labelled():
            if isinstance(field, PresenceField):
                members.append(f"{slot.name}_{field.name} : bits({pattern.run(letter).width})")
                continue
            state = field.state.get()
            storage = _width_type(spec, _group(spec, state))[1]
            members.append(f"{field.name} : {_register_type(state, storage)}")
            if state.role is not RegisterRole.FLAGS:
                writes.append(f"  {state.name} = state.{field.name};")

    def body(value: int) -> list[str]:
        placed, size = record.layout(value)
        places = iter(placed)
        reads, starts, checks = [], {}, []
        used = 0
        # The presence fields first: a register's read needs the bit of its unit.
        for slot, place in zip(record.slots, _slot_places(spec, record, placed), strict=True):
            if isinstance(slot, RegisterSlot):
                continue
            pattern = slot.bit_patterns()[0]
            for letter, field in slot.fields.labelled():
                if isinstance(field, PresenceField):
                    starts[f"{slot.name}_{field.name}"] = 8 * place.offset + pattern.run(letter).lsb
        for slot in record.slots:
            if not isinstance(slot, RegisterSlot):
                place = next(places)
                pattern = slot.bit_patterns()[0]
                low = 8 * place.offset
                for letter, field in slot.fields.labelled():
                    run = pattern.run(letter)
                    bits = f"value[{low + run.msb} .. {low + run.lsb}]"
                    if isinstance(field, PresenceField):
                        used |= ((1 << run.width) - 1) << (low + run.lsb)
                        reads.append(f"{slot.name}_{field.name} = {bits}")
                        continue
                    state = field.state.get()
                    # A reserved bit of the register that the field holds holds no register value.
                    layout = state.bit_layout.layout
                    held = (1 << run.width) - 1 & ~(layout.reserved_mask if layout is not None else 0)
                    used |= held << (low + run.lsb)
                    reads.append(f"{field.name} = {_typed(state, _width_type(spec, _group(spec, state))[1], bits)}")
                continue
            for register in slot.expand(spec.registry):
                place = next(places)
                group = _group(spec, register)
                storage = _width_type(spec, group)[1]
                low = 8 * place.offset
                if isinstance(group.width, int):
                    width = group.width
                    layout = register.bit_layout.layout
                    held = (1 << width) - 1 & ~(layout.reserved_mask if layout is not None else 0)
                    saved = f"value[{low + width - 1} .. {low}]"
                    sized = str(width)
                else:
                    width = spec.width_rules[group.width].bits(value)
                    held = (1 << width) - 1
                    saved = f"sail_zero_extend(value[{low + width - 1} .. {low}], sizeof({group.identity}_width))"
                    sized = f"sizeof({group.identity}_width)"
                typed = _typed(register, storage, saved)
                if register.name not in presence:
                    used |= held << low
                    reads.append(f"{register.name} = {typed}")
                    continue
                member, bit, initial = presence[register.name]
                if initial >> width:
                    raise LoadError(f"{record.path}: the initial value of {register.name} is wider than {width} bits")
                unit_bits = 8 * place.size
                used |= ((1 << unit_bits) - 1) << low
                present = f"value[{starts[member] + bit}] == bitone"
                if reserved := (1 << unit_bits) - 1 & ~held:
                    unit = f"value[{low + unit_bits - 1} .. {low}]"
                    test = f"({unit} & 0x{reserved:0{unit_bits // 4}X}) != sail_zeros({unit_bits})"
                    checks.append(f"  if {present} & {test} then raise_event(RESERVED_CONTROL_BITS);")
                initialized = _typed(register, storage, f"get_slice_int({sized}, {initial}, 0)")
                reads.append(f"{register.name} = if {present} then {typed} else {initialized}")
        if reserved := (1 << 8 * size) - 1 & ~used:
            test = f"(value & 0x{reserved:0{2 * size}X}) != sail_zeros({8 * size})"
            checks.insert(0, f"  if {test} then raise_event(RESERVED_CONTROL_BITS);")
        return [
            f"  let location : address = implicit_location(ref {STATE_RECORD_SEGMENT}, offset);",
            f"  let translations = translate_aligned(location, {size}, {record.align}, ACCESS_LOAD, user_domain());",
            f"  let value : bits({8 * size}) = physical_read({size}, translations);",
            *checks,
            f"  struct {{{', '.join(reads)}}}",
        ]

    return [
        f"struct {name} = {{{', '.join(members)}}}",
        "",
        HELPER.format(area="State Records"),
        f"val read_{name} : bits(64) -> {name}",
        f"function read_{name}(offset) = {{",
        *_by_value(rule, body),
        "}",
        "",
        HELPER.format(area="State Records"),
        f"val restore_{name} : {name} -> unit",
        f"function restore_{name}(state) = {{",
        *writes,
        *ruled,
        "  ()",
        "}",
        "",
    ]


def _slot_places(spec: IsaSpec, record: StateRecord, placed: list[Any]) -> list[Any]:
    """The place of each slot of a record: the place of its first unit."""
    places = iter(placed)
    found = []
    for slot in record.slots:
        count = len(slot.expand(spec.registry)) if isinstance(slot, RegisterSlot) else 1
        units = [next(places) for _ in range(count)]
        found.append(units[0])
    return found


def _reset_state(spec: IsaSpec) -> Iterator[tuple[Register | ControlRegister, str, int | None]]:
    """Each register and control register with its storage, and its bits when its width is fixed."""
    for entity in spec.registry:
        if isinstance(entity, Register):
            group = _group(spec, entity)
            bits = _group_bits(spec, group) if isinstance(group.width, int) else None
            yield entity, _width_type(spec, group)[1], bits
        elif isinstance(entity, ControlRegister):
            yield entity, f"bits({ControlRegister.layout_bits})", ControlRegister.layout_bits


def _reset(spec: IsaSpec, kind: str) -> list[str]:
    """<kind>_reset_registers(): each register and control register takes its reset value of kind (warm or cold), as
    the Reset section of the Events chapter gives: a number, or the value that another register held before the reset;
    a preserved register and a register with an implementation value keep their value. The FLAGS write of RESET writes
    the FLAGS register, so the warm reset does not write it. A cold reset takes the platform values as
    platform_reset_values: each register with a platform value holds the value that the platform supplies, and a
    register that takes the value of such a register takes that value.
    """
    sources, writes, platform = [], [], []
    for entity, storage, bits in _reset_state(spec):
        if kind == "warm" and isinstance(entity, Register) and entity.role is RegisterRole.FLAGS:
            continue
        value = entity.reset.warm if kind == "warm" else entity.reset.cold
        if value in ("preserve", "implementation"):
            continue
        if value == "platform":
            if kind == "warm":
                raise LoadError(f"{entity.path}: a warm reset has no platform value")
            platform.append((entity, storage))
            continue
        if isinstance(value, int):
            if value == 0:
                writes.append(f"  {entity.name} = {_typed(entity, storage, 'zeros()')};")
                continue
            if bits is None:
                raise LoadError(f"{entity.path}: a register of a width rule has a {kind} reset value that is not 0")
            writes.append(f"  {entity.name} = {_typed(entity, storage, f'get_slice_int({bits}, {value}, 0)')};")
            continue
        source = value.source.get()
        if not isinstance(source, (Register, ControlRegister)):
            raise LoadError(
                f"{entity.path}: the {kind} reset takes the value of {source.path}, which is not a register"
            )
        source_storage = (
            _width_type(spec, _group(spec, source))[1]
            if isinstance(source, Register)
            else f"bits({ControlRegister.layout_bits})"
        )
        sources.append(f"  let before_{source.name} = {_bits_of(source, source_storage)};")
        writes.append(f"  {entity.name} = {_typed(entity, storage, f'before_{source.name}')};")
    supplied = [
        f"  {entity.name} = {_typed(entity, storage, f'platform.{entity.name}')};" for entity, storage in platform
    ]
    fields = ", ".join(f"{entity.name} : {storage}" for entity, storage in platform)
    declaration = [f"struct platform_reset_values = {{{fields}}}", ""] if kind == "cold" else []
    parameter = ("platform_reset_values", "platform") if kind == "cold" else ("unit", "")
    return [
        *declaration,
        f"val {kind}_reset_registers : {parameter[0]} -> unit",
        f"function {kind}_reset_registers({parameter[1]}) = {{",
        *supplied,
        *dict.fromkeys(sources),
        *writes,
        "  ()",
        "}",
        "",
    ]
