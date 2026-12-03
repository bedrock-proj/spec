"""The decode that the encoding declarations give (U-012), in the order of the Decode Results section of the Instruction
Encoding chapter: the length, the opcode space, the form whose fixed bits match, the CPUID predicates that the form
requires, its field values, the field sums, the layout of each EA operand, the required length, the extended EA
descriptors and the operand overlaps.

decode(record) gives an instruction: a clause <INSTRUCTION>_FORM<k> of the union instruction per form, holding a
struct of the form's operands. The record holds byte i of the instruction in bits 8i + 7 .. 8i.
"""

from __future__ import annotations

import re
from collections.abc import Iterable
from pathlib import Path

from bedrock.bits import BitPattern
from bedrock.control_register import ControlRegister
from bedrock.cpuid.field import CpuidField
from bedrock.ea.address import Address, FieldRegister, FixedRegister, Update
from bedrock.ea.form import EaForm
from bedrock.ea.form.compact import CompactForm
from bedrock.ea.form.compact.escape import EscapeForm
from bedrock.ea.form.extended import ExtendedForm
from bedrock.ea.profile import EaProfile
from bedrock.errors import LoadError
from bedrock.instruction import Instruction
from bedrock.instruction.form import Form, FormVariant
from bedrock.instruction.operand import Operand
from bedrock.instruction.operand.control_register import ControlRegisterOperand
from bedrock.instruction.operand.cpuid_index import CpuidIndexOperand
from bedrock.instruction.operand.ea import EaOperand
from bedrock.instruction.operand.fixed_immediate import FixedImmediateOperand
from bedrock.instruction.operand.fixed_register import FixedRegisterOperand
from bedrock.instruction.operand.fixed_size import FixedSizeOperand
from bedrock.instruction.operand.group import GroupOperand
from bedrock.instruction.operand.group.register import RegisterOperand
from bedrock.instruction.operand.group.register_pair import RegisterPairOperand
from bedrock.instruction.operand.mixin.addressing import AddressingMixin
from bedrock.instruction.operand.mixin.number import NumberMixin
from bedrock.instruction.operand.next_instruction import NextInstructionOperand
from bedrock.instruction.operand.relative_target import RelativeTargetOperand
from bedrock.instruction.operand.size import SizeOperand
from bedrock.instruction.operand.table import TableOperand
from bedrock.isa import IsaSpec
from bedrock.local_name import LocalName
from bedrock.opcode_space import OpcodeSpace
from bedrock.opcode_space.table import OpcodeSpaceTable
from bedrock.register import Register
from bedrock.register.group import RegisterGroup
from bedrock.sail import cpuid
from bedrock.sail.generate import (
    HELPER,
    INSTRUCTION_FILE,
    RELATIVE_BITS,
    _declared,
    _group,
    _group_type,
    _register_type,
    _table_type,
    _width_type,
    beside,
    form_function,
    updated_group,
)

# The EA chapter's segment of a memory form without a segment field: SS for an SP base, CS for a PC base, else DS.
_SEGMENT_OF_BASE = {"isa/registers/SPECIAL/SP": "SS", "isa/registers/SPECIAL/PC": "CS"}
_DEFAULT_SEGMENT = "DS"
_UPDATE = {None: "EA_UPDATE_NONE", Update.POST_INC: "EA_UPDATE_POST_INC", Update.PRE_DEC: "EA_UPDATE_PRE_DEC"}
# Beside a profile's declaration: the value function ea_<kind> of each form kind of the profile that gives a value.
EA_FILE = "ea.sail"
# The bits of the instruction that the first two stages of the decode read: bits 7 through 2 of byte 0 give the
# encoded length, and byte 0 with bits 7 through 2 of byte 1 give the opcode space.
HEADER_BITS = 6
HEAD_BITS = 14


def decode(spec: IsaSpec) -> str:
    table = _opcode_table(spec)
    builder = _Decode(spec, table)
    return "\n".join(["// Generated from the declarations. Do not edit.", "", *builder.lines()])


def _opcode_table(spec: IsaSpec) -> OpcodeSpaceTable:
    (table,) = [entity for entity in spec.registry if isinstance(entity, OpcodeSpaceTable)]
    return table


def _bits(value: int, width: int) -> str:
    return f"0b{value:0{width}b}"


def _within(name: str, width: int, values: Iterable[int]) -> str:
    """A Sail condition that the bits of name are one of values, as a match on the bits: each value, or each other value
    when those are fewer. A match keeps the type check of a long list fast, where a chain of | does not.
    """
    chosen = set(values)
    others = set(range(1 << width)) - chosen
    listed, result = (sorted(others), "false") if len(others) < len(chosen) else (sorted(chosen), "true")
    if not others:
        return "true"
    rest = "true" if result == "false" else "false"
    arms = "".join(f"{_bits(value, width)} => {result}, " for value in listed)
    return f"((match {name} {{{arms}_ => {rest}}}) : bool)"


class _Decode:
    def __init__(self, spec: IsaSpec, table: OpcodeSpaceTable) -> None:
        self.spec = spec
        self.table = table
        self.selectors: dict[tuple[str, int, int], str] = {}
        self.selector_lines: list[str] = []
        self.events = {
            "default": table.default_event.get().identity,
            "reserved": table.reserved_value_event.get().identity,
            "unavailable": table.unavailable_event.get().identity,
            "relation": table.operand_relation_event.get().identity,
            "truncated": table.truncated_event.get().identity,
        }

    # Registers.

    def register(self, path: str) -> str:
        found = self.spec.registry.get(path)
        if not isinstance(found, Register):
            raise LoadError(f"{path}: not a register")
        return found.name

    def register_type(self, group: RegisterGroup) -> str:
        return f"register({_group_type(self.spec, group)})"

    def select(self, group: RegisterGroup, width: int, per_value: int = 1) -> str:
        """select_<GROUP>(value): the register of the group whose encoding is value * per_value; a pair gives the
        registers encoded 2n and 2n + 1.
        """
        key = (group.path, width, per_value)
        if key in self.selectors:
            return self.selectors[key]
        name = f"select_{group.identity}_{width}" + ("_pair" if per_value == 2 else "")
        self.selectors[key] = name
        members = {register.encoding: register for register in group.members if register.encoding is not None}
        held = self.register_type(group)
        result = f"({held}, {held})" if per_value == 2 else held
        arms = []
        for value in range(1 << width):
            chosen = [members.get(value * per_value + step) for step in range(per_value)]
            if all(chosen):
                refs = ", ".join(f"ref {register.name}" for register in chosen if register is not None)
                arms.append(f"  {_bits(value, width)} => {'(' + refs + ')' if per_value == 2 else refs},")
        if len(arms) < 1 << width:
            arms.append(f"  _ => raise_event({self.events['reserved']}),")
        self.selector_lines += [
            f"val {name} : bits({width}) -> {result}",
            f"function {name}(value) = match value {{",
            *arms,
            "}",
            "",
        ]
        return name

    # Effective addresses.

    def profiles(self) -> list[EaProfile]:
        return [entity for entity in self.spec.registry if isinstance(entity, EaProfile)]

    @staticmethod
    def form_name(form: EaForm) -> str:
        parent = form.path.rsplit("/", 1)[0].rsplit("/", 1)[-1]
        return f"{parent}_{form.identity}"

    def ea_types(self) -> list[str]:
        forms = {self.form_name(form): None for profile in self.profiles() for form in profile.all_forms}
        general = self.register_type(self.general())
        return [
            f"enum ea_profile = {{{', '.join(f'EA_PROFILE_{profile.identity}' for profile in self.profiles())}}}",
            f"enum ea_form = {{{', '.join(forms)}}}",
            f"enum ea_update = {{{', '.join(_UPDATE.values())}}}",
            "",
            "// A decoded EA operand. payload is the payload of the form, sign-extended when it is signed, and",
            "// payload_bits its width (0 when the form has none).",
            "struct effective_address = {",
            "  profile : ea_profile,",
            "  form : ea_form,",
            "  segment : register(SEGMENT_value),",
            f"  base : option({general}),",
            "  base_update : ea_update,",
            f"  index : option({general}),",
            "  index_update : ea_update,",
            "  payload : bits(64),",
            "  payload_bits : int,",
            "}",
            "",
        ]

    def general(self) -> RegisterGroup:
        return updated_group(self.spec)

    def address(
        self, profile: EaProfile, form: EaForm, address: Address, pattern: BitPattern, source: str
    ) -> list[str]:
        """The fields of the effective_address that an address of a form gives; source holds the bits of pattern."""
        fields = form.register_fields()

        def field_value(letter: str) -> str:
            run = pattern.run(letter)
            selector = self.select(fields[letter].group.get(), run.width)
            return f"{selector}({source}[{run.msb} .. {run.lsb}])"

        def term(found: FieldRegister | FixedRegister | None) -> tuple[str, str]:
            if found is None:
                return "None()", _UPDATE[None]
            if isinstance(found, FieldRegister):
                return f"Some({field_value(found.field)})", _UPDATE[found.update]
            return f"Some(ref {self.register(found.target.path)})", _UPDATE[found.update]

        if address.segment is not None:
            segment = field_value(address.segment)
        elif isinstance(address.base, FixedRegister) and address.base.target.path in _SEGMENT_OF_BASE:
            segment = f"ref {_SEGMENT_OF_BASE[address.base.target.path]}"
        else:
            segment = f"ref {_DEFAULT_SEGMENT}"
        base, base_update = term(address.base)
        index, index_update = term(address.index)
        return [
            f"profile = EA_PROFILE_{profile.identity}",
            f"form = {self.form_name(form)}",
            f"segment = {segment}",
            f"base = {base}",
            f"base_update = {base_update}",
            f"index = {index}",
            f"index_update = {index_update}",
        ]

    def profile_lines(self, profile: EaProfile) -> list[str]:
        """<PROFILE>_layout(compact): the descriptor bytes and the payload bits that a compact value selects.
        <PROFILE>_decode(compact, descriptor, payload): the effective_address.
        """
        bits = profile.compact_bits
        layout, decoded = [], []
        escapes: dict[int, list[ExtendedForm]] = {}
        for form in profile.all_forms:
            if isinstance(form, ExtendedForm):
                escapes.setdefault(form.descriptor_length(), []).append(form)
        for form in profile.all_forms:
            if isinstance(form, ExtendedForm):
                continue
            assert isinstance(form, CompactForm)
            for found in form.encodings():
                pattern = found.pattern
                test = f"(compact & {_bits(pattern.fixed_mask, bits)}) == {_bits(pattern.fixed_value, bits)}"
                width = found.payload.bits if found.payload is not None else 0
                # A floating-point payload is the encoding itself and has no sign.
                signed = bool(getattr(found.payload, "signed", False))
                descriptor = found.variant.descriptor_bytes if isinstance(form, EscapeForm) else 0
                layout.append(f"  if {test} then ({descriptor}, {width}) else")
                extend = (
                    "sail_zeros(64)"
                    if width == 0
                    else f"sail_{'sign' if signed else 'zero'}_extend(payload[{width - 1} .. 0], 64)"
                )
                tail = [f"payload = {extend}", f"payload_bits = {width}"]
                if isinstance(form, EscapeForm):
                    decoded.append(f"  if {test} then {{")
                    decoded += self.descriptor_lines(profile, escapes.get(descriptor, []), descriptor, tail)
                    decoded.append("  } else")
                    continue
                address = getattr(form, "address", None) or Address()
                fields = ", ".join([*self.address(profile, form, address, pattern, "compact"), *tail])
                decoded.append(f"  if {test} then struct {{{fields}}} else")
        default = f"raise_event({profile.default_event.get().identity})"
        name = profile.identity
        return [
            f"val {name}_layout : bits({bits}) -> (int, {{0, 8, 16, 32, 64}})",
            f"function {name}_layout(compact) =",
            *layout,
            f"  {default}",
            "",
            f"val {name}_decode : (bits({bits}), bits(16), bits(64)) -> effective_address",
            f"function {name}_decode(compact, descriptor, payload) =",
            *decoded,
            f"  {default}",
            "",
        ]

    def descriptor_lines(
        self, profile: EaProfile, forms: list[ExtendedForm], length: int, tail: list[str]
    ) -> list[str]:
        width = 8 * length
        lines = [f"    let descriptor : bits({width}) = descriptor[{width - 1} .. 0];"]
        for form in forms:
            pattern = form.encoding
            test = f"(descriptor & {_bits(pattern.fixed_mask, width)}) == {_bits(pattern.fixed_value, width)}"
            fields = ", ".join([*self.address(profile, form, form.address, pattern, "descriptor"), *tail])
            lines.append(f"    if {test} then struct {{{fields}}} else")
        lines.append(f"    raise_event({profile.default_event.get().identity})")
        return lines

    # Instructions.

    def operand_type(self, operand: Operand) -> str:
        if isinstance(operand, (SizeOperand, FixedSizeOperand, FixedImmediateOperand)):
            return "int"
        if isinstance(operand, TableOperand):
            return _table_type(self.spec, operand.table.get())
        if isinstance(operand, RegisterPairOperand):
            held = self.register_type(operand.group.get())
            return f"({held}, {held})"
        if isinstance(operand, RegisterOperand):
            return self.register_type(operand.group.get())
        if isinstance(operand, FixedRegisterOperand):
            register = operand.target.get()
            return f"register({_register_type(register, _width_type(self.spec, _group(self.spec, register))[1])})"
        if isinstance(operand, EaOperand):
            return "effective_address"
        if isinstance(operand, ControlRegisterOperand):
            return f"bits({ControlRegister.selector_bits})"
        if isinstance(operand, (NumberMixin, RelativeTargetOperand, CpuidIndexOperand)):
            return "bits(64)"
        if isinstance(operand, NextInstructionOperand) or operand.parts:
            return "unit"
        raise LoadError(f"{operand.name}: no decode for operands of the kind {type(operand).__name__}")

    def form_lines(self, instruction: Instruction, number: int, form: Form) -> list[str]:
        clause = f"{instruction.identity}_FORM{number}"
        operands = list(form.operands())
        fields = ", ".join(f"{operand.name} : {self.operand_type(operand)}" for operand in operands)
        if operands:
            self.structs += [f"struct {clause}_operands = {{{fields}}}", ""]
        self.clauses.append(f"  {clause} : {clause + '_operands' if operands else 'unit'},")
        lines: list[str] = []
        space = form.opcode_space.get()
        for variant_number, variant in enumerate(form.variants):
            lines += self.variant_lines(instruction, clause, form, space, variant, variant_number)
        return lines

    def variant_lines(
        self,
        instruction: Instruction,
        clause: str,
        form: Form,
        space: OpcodeSpace,
        variant: FormVariant,
        number: int,
    ) -> list[str]:
        where = f"{instruction.path} form {clause}"
        pattern = variant.encoding
        width = space.bits
        fixed = (
            f"(opcode[{width - 1} .. 0] & {_bits(pattern.fixed_mask, width)}) == {_bits(pattern.fixed_value, width)}"
        )
        allowed = []
        for letter, operand in form.fields.labelled():
            run = pattern.run(letter)
            values = operand.field_values(letter, run.width, where)
            if values is not None:
                allowed.append(_within(f"opcode[{run.msb} .. {run.lsb}]", run.width, values))
        name = f"decode_{clause}_{number}"
        if instruction.landing:
            self.landings.append((space, fixed))
        self.matches.setdefault(space.name, []).append(
            (fixed, " & ".join(f"({test})" for test in [fixed, *allowed]), name)
        )
        self.required.setdefault(space.name, []).append((pattern, form.requirements, where))
        body = [f"  let opcode : bits({8 * space.bytes}) = {_opcode(space.bytes)};"]
        values: dict[str, str] = {}
        sizes: dict[str, str] = {}
        for letter, operand in form.fields.labelled():
            run = pattern.run(letter)
            raw = f"field_{letter}"
            body.append(f"  let {raw} : bits({run.width}) = opcode[{run.msb} .. {run.lsb}];")
            value = self.field_value(operand, raw, run.width, sizes)
            if isinstance(operand, SizeOperand):
                body.append(f"  let size_{letter} : int = {value};")
                value = sizes[operand.name] = f"size_{letter}"
            values[operand.name] = value
        for limit in form.sums:
            first, second = (part.get() for part in limit.operands)
            total = f"unsigned({values[first.name]}) + unsigned({values[second.name]})"
            body.append(f"  if {total} >= {sizes[limit.below.get().name]} then raise_event({self.events['reserved']});")
        eas = [(letter, operand) for letter, operand in form.fields.labelled() if isinstance(operand, EaOperand)]
        layout_name = f"layout_{clause}_{number}"
        layout, results = self.layout_lines(layout_name, space, pattern, form, variant, eas)
        names = ", ".join(result for result, _ in results)
        body.append(f"  let {f'({names})' if len(results) > 1 else names} = {layout_name}(opcode);")
        body.append(f"  if required > length then raise_event({self.events['truncated']});")
        for letter, operand in eas:
            body.append(
                f"  let ea_{letter} = {operand.profile.get().identity}_decode(field_{letter},"
                f" record_descriptor(record, descriptor_at_{letter}, descriptor_{letter}),"
                f" record_payload(record, payload_at_{letter}, payload_bits_{letter}));"
            )
            for excluded in operand.exclude:
                found = excluded.get()
                if isinstance(found, ExtendedForm):
                    body.append(
                        f"  if ea_{letter}.form == {self.form_name(found)} then raise_event({self.events['reserved']});"
                    )
            values[operand.name] = f"ea_{letter}"
        for operand in form.payload:
            bits = variant.bits[operand.name]
            raw = f"record_payload(record, payload_at_{operand.name}, {bits})"
            typed = f"payload_value_{operand.name} : {self.payload_type(operand)}"
            body.append(f"  let {typed} = {self.payload_value(operand, raw, bits)};")
            values[operand.name] = f"payload_value_{operand.name}"
        for operand in form.fixed:
            values[operand.name] = self.fixed_value(operand)
        for overlap in form.overlaps:
            first, second = (part.get() for part in overlap.operands)
            body.append(f"  if {self.same_state(form, first, second)} then raise_event({self.events['relation']});")
        fields = ", ".join(f"{operand.name} = {values[operand.name]}" for operand in form.operands())
        body.append(f"  {clause}(struct {{{fields}}})" if fields else f"  {clause}()")
        return [
            *layout,
            f"val {name} : (int, instruction_record) -> instruction",
            f"function {name}(length, record) = {{",
            *body,
            "}",
            "",
        ]

    def layout_lines(
        self,
        name: str,
        space: OpcodeSpace,
        pattern: BitPattern,
        form: Form,
        variant: FormVariant,
        eas: list[tuple[str, EaOperand]],
    ) -> tuple[list[str], list[tuple[str, str]]]:
        """layout_<variant>(opcode): the payload layout of a form variant from the bytes of its opcode space, as the
        Instruction Record and Payload Order sections of the Instruction Encoding chapter give. Returns its lines and
        its results with their types, the last being the required length.
        """
        lines, results = [], []
        for letter, operand in eas:
            run = pattern.run(letter)
            lines.append(f"  let field_{letter} : bits({run.width}) = opcode[{run.msb} .. {run.lsb}];")
            layout = f"{operand.profile.get().identity}_layout(field_{letter})"
            lines.append(f"  let (descriptor_{letter}, payload_bits_{letter}) = {layout};")
        # Each part starts where the one before it ends; the last end is the required length.
        cursor = str(space.bytes)
        for letter, _ in eas:
            results.append((f"descriptor_at_{letter}", "int"))
            lines.append(f"  let descriptor_at_{letter} : int = {cursor};")
            cursor = f"descriptor_at_{letter} + descriptor_{letter}"
        for letter, _ in eas:
            results += [(f"descriptor_{letter}", "int"), (f"payload_at_{letter}", "int")]
            results.append((f"payload_bits_{letter}", "{0, 8, 16, 32, 64}"))
            lines.append(f"  let payload_at_{letter} : int = {cursor};")
            cursor = f"payload_at_{letter} + byte_count(payload_bits_{letter})"
        for operand in form.payload:
            results.append((f"payload_at_{operand.name}", "int"))
            lines.append(f"  let payload_at_{operand.name} : int = {cursor};")
            cursor = f"payload_at_{operand.name} + {variant.bits[operand.name] // 8}"
        results.append(("required", "int"))
        types = ", ".join(kind for _, kind in results)
        values = ", ".join([*(result for result, _ in results[:-1]), cursor])
        returned = f"({types})" if len(results) > 1 else types
        head = [f"val {name} : bits({8 * space.bytes}) -> {returned}"]
        if not lines:
            return [*head, f"function {name}(_) = {cursor}", ""], results
        body = [*lines, f"  ({values})" if len(results) > 1 else f"  {cursor}"]
        argument = "opcode" if eas else "_"
        return [*head, f"function {name}({argument}) = {{", *body, "}", ""], results

    def field_value(self, operand: Operand, raw: str, width: int, sizes: dict[str, str]) -> str:
        if isinstance(operand, SizeOperand):
            arms = ", ".join(f"{_bits(row.value, width)} => {row.target.bytes * 8}" for row in operand.table.get().rows)
            value = f"match {raw} {{{arms}, _ => raise_event({self.events['reserved']})}}"
            sizes[operand.name] = f"({value})"
            return f"({value})"
        if isinstance(operand, TableOperand):
            source = operand.table.get()
            name = _table_type(self.spec, source)
            return f"{name}_bits_backwards({raw}[{source.width - 1} .. 0])"
        if isinstance(operand, RegisterPairOperand):
            return f"{self.select(operand.group.get(), width, 2)}({raw})"
        if isinstance(operand, RegisterOperand):
            return f"{self.select(operand.group.get(), width)}({raw})"
        if isinstance(operand, EaOperand):
            return raw
        if isinstance(operand, NumberMixin):
            return f"sail_{'sign' if operand.signed else 'zero'}_extend({raw}, 64)" if width < 64 else raw
        if isinstance(operand, RelativeTargetOperand):
            return f"sail_sign_extend({raw}, 64)" if width < 64 else raw
        if isinstance(operand, CpuidIndexOperand):
            return f"sail_zero_extend({raw}, 64)" if width < 64 else raw
        raise LoadError(f"{operand.name}: no decode for a field operand of the kind {type(operand).__name__}")

    def payload_type(self, operand: Operand) -> str:
        if isinstance(operand, ControlRegisterOperand):
            return f"bits({ControlRegister.selector_bits})"
        if isinstance(operand, TableOperand):
            return _table_type(self.spec, operand.table.get())
        return "bits(64)"

    def payload_value(self, operand: Operand, raw: str, bits: int) -> str:
        if isinstance(operand, ControlRegisterOperand):
            return f"{raw}[{ControlRegister.selector_bits - 1} .. 0]"
        signed = isinstance(operand, RelativeTargetOperand) or (isinstance(operand, NumberMixin) and operand.signed)
        if isinstance(operand, TableOperand):
            # A value that the payload does not take is reserved (Decode Results).
            source = operand.table.get()
            name = _table_type(self.spec, source)
            taken = operand.payload_values(bits, operand.name)
            rows = [row for row in source.rows if taken is None or row.value in taken]
            arms = ", ".join(f"{_bits(row.value, bits)} => {name}_{row.names()[0]}" for row in rows)
            return f"(match {raw}[{bits - 1} .. 0] {{{arms}, _ => raise_event({self.events['reserved']})}})"
        if bits == 64:
            return raw
        return f"sail_{'sign' if signed else 'zero'}_extend({raw}[{bits - 1} .. 0], 64)"

    def fixed_value(self, operand: Operand) -> str:
        if isinstance(operand, FixedSizeOperand):
            return str(operand.size.get().bytes * 8)
        if isinstance(operand, FixedImmediateOperand):
            return str(operand.value)
        if isinstance(operand, FixedRegisterOperand):
            return f"ref {operand.target.get().name}"
        if isinstance(operand, NextInstructionOperand) or operand.parts:
            return "()"
        raise LoadError(f"{operand.name}: no decode for a fixed operand of the kind {type(operand).__name__}")

    def same_state(self, form: Form, first: Operand, second: Operand) -> str:
        """The two operands name the same register: a register field of one selects a register that a register field
        of the other selects, in the same group. An operand made of other operands names the registers of its parts.
        """
        letters = {operand.name: letter for letter, operand in form.fields.labelled()}

        def fields(operand: Operand) -> list[tuple[str, str, int]]:
            if operand.parts:
                return [found for part in operand.parts for found in fields(part.get())]
            if isinstance(operand, GroupOperand) and operand.name in letters:
                per_value = operand.per_value
                return [(operand.group.get().path, f"field_{letters[operand.name]}", per_value)]
            return []

        terms = [
            f"(unsigned({a}) * {a_per} <= unsigned({b}) * {b_per} + {b_per - 1}"
            f" & unsigned({b}) * {b_per} <= unsigned({a}) * {a_per} + {a_per - 1})"
            for a_group, a, a_per in fields(first)
            for b_group, b, b_per in fields(second)
            if a_group == b_group
        ]
        if not terms:
            raise LoadError(f"an overlap of {first.name} and {second.name} needs register fields of one group")
        return "(" + " | ".join(terms) + ")"

    # The decode.

    def space_lines(self, space: OpcodeSpace) -> list[str]:
        arms = self.matches.get(space.name, [])
        # Each test is a function of its own, so that a test adds no constraint to the type check of the tests after it.
        opcode = f"bits({8 * space.bytes})"
        lines = []
        for _, full, name in arms:
            lines += [f"val matches_{name} : {opcode} -> bool", f"function matches_{name}(opcode) = {full}", ""]
        if arms:
            lines += [
                f"val fixed_{space.name} : {opcode} -> bool",
                f"function fixed_{space.name}(opcode) = {{",
                "  var found : bool = false;",
                *(f"  if {fixed} then found = true;" for fixed, _, _ in arms),
                "  found",
                "}",
                "",
            ]
        lines += self.available_lines(space)
        lines.append(f"val decode_{space.name} : (int, instruction_record) -> instruction")
        if not arms:
            return [*lines, f"function decode_{space.name}(_, _) = raise_event({self.events['default']})", ""]
        lines += [
            f"function decode_{space.name}(length, record) = {{",
            f"  let opcode : {opcode} = {_opcode(space.bytes)};",
            f"  available_{space.name}(opcode);",
        ]
        for _, _, name in arms:
            lines.append(f"  if matches_{name}(opcode) then {name}(length, record) else")
        lines.append(f"  if fixed_{space.name}(opcode) then raise_event({self.events['reserved']}) else")
        lines += [f"  raise_event({self.events['default']})", "}", ""]
        return lines

    def available_lines(self, space: OpcodeSpace) -> list[str]:
        """available_<SPACE>(opcode): the form whose fixed bits match raises the unavailable event while a CPUID
        predicate that it requires is 0. Two forms whose fixed bits can both match require the same predicates.
        """
        width = space.bits
        required = self.required.get(space.name, [])
        for index, (pattern, fields, where) in enumerate(required):
            for other, other_fields, other_where in required[index + 1 :]:
                shared = pattern.fixed_mask & other.fixed_mask
                same = pattern.fixed_value & shared == other.fixed_value & shared
                if same and [field.path for field in fields] != [field.path for field in other_fields]:
                    raise LoadError(f"{where} and {other_where} match the same fixed bits and require other CPUID bits")
        checks = []
        for pattern, fields, _ in required:
            if not fields:
                continue
            fixed = (
                f"(opcode[{width - 1} .. 0] & {_bits(pattern.fixed_mask, width)})"
                f" == {_bits(pattern.fixed_value, width)}"
            )
            condition = " & ".join(f"{cpuid.predicate(self.spec, field)}" for field in fields)
            checks.append(f"  if {fixed} & not({condition}) then raise_event({self.events['unavailable']});")
        signature = f"val available_{space.name} : bits({8 * space.bytes}) -> unit"
        if not checks:
            return [signature, f"function available_{space.name}(_) = ()", ""]
        return [signature, f"function available_{space.name}(opcode) = {{", *checks, "  ()", "}", ""]

    def top_lines(self) -> list[str]:
        """The three stages of the decode and decode(record). encoded_length(header) takes bits 7 through 2 of byte 0,
        opcode_space_of(head) takes byte 0 and bits 7 through 2 of byte 1, and the decode of a form variant takes its
        payload layout from layout_<variant>(opcode), which takes the bytes of its opcode space.
        """
        field = self.table.length.field
        length_arms, space_arms, names = [], [], []
        for space in self.table.spaces:
            framing = space.framing
            if framing.width > HEADER_BITS:
                raise LoadError(f"{space.name}: the framing is longer than bits 7 through 2 of byte 0")
            shift = HEADER_BITS - framing.width
            test = (
                f"(header & {_bits(framing.fixed_mask << shift, HEADER_BITS)})"
                f" == {_bits(framing.fixed_value << shift, HEADER_BITS)}"
            )
            head_shift = shift + HEAD_BITS - HEADER_BITS
            head_test = (
                f"(head & {_bits(framing.fixed_mask << head_shift, HEAD_BITS)})"
                f" == {_bits(framing.fixed_value << head_shift, HEAD_BITS)}"
            )
            names.append(f"OPCODE_SPACE_{space.name}")
            if self.table.extended(space):
                run = framing.run(field)
                value = f"unsigned(header[{run.msb + shift} .. {run.lsb + shift}])"
                invalid = " | ".join(f"{value} == {item}" for item in self.table.length.invalid) or "false"
                length = f"Some({self.table.length.base} + {value})"
                arm = f"  if {test} then {{ if {invalid} then None() else {length} }} else"
                class_start = HEAD_BITS - framing.width - 1
                class_end = class_start - self.table.class_bits + 1
                if class_end < 0:
                    raise LoadError(f"{space.name}: the class value is not inside the first {HEAD_BITS} bits")
                selected = f"head[{class_start} .. {class_end}]"
                for item in space.classes or ():
                    selects = f"{head_test} & {item.start} <= unsigned({selected}) & unsigned({selected}) <= {item.end}"
                    space_arms.append(f"  if {selects} then Some(OPCODE_SPACE_{space.name}) else")
            else:
                arm = f"  if {test} then Some({space.bytes}) else"
                space_arms.append(f"  if {head_test} then Some(OPCODE_SPACE_{space.name}) else")
            if arm not in length_arms:
                length_arms.append(arm)
        decode_arms = [
            f"    Some(OPCODE_SPACE_{space.name}) => {{ if length < {space.bytes} then"
            f" raise_event({self.events['truncated']}); decode_{space.name}(length, record) }},"
            for space in self.table.spaces
        ]
        return [
            "// The encoded length of an instruction from bits 7 through 2 of its byte 0, or None for a length that no",
            "// encoding has.",
            f"val encoded_length : bits({HEADER_BITS}) -> option(int)",
            "function encoded_length(header) =",
            *length_arms,
            "  None()",
            "",
            "// The encoded length of an instruction from bits 7 through 2 of its byte 0, as a decode check.",
            f"val instruction_length : bits({HEADER_BITS}) -> int",
            "function instruction_length(header) = match encoded_length(header) {",
            "  Some(length) => length,",
            f"  None() => raise_event({self.events['default']}),",
            "}",
            "",
            f"enum opcode_space = {{{', '.join(names)}}}",
            "",
            "// The opcode space of an instruction from its byte 0 and bits 7 through 2 of its byte 1, or None when no",
            "// opcode space has them.",
            f"val opcode_space_of : bits({HEAD_BITS}) -> option(opcode_space)",
            "function opcode_space_of(head) =",
            *space_arms,
            "  None()",
            "",
            "val decode : instruction_record -> instruction",
            "function decode(record) = {",
            f"  let length = instruction_length(record[7 .. {8 - HEADER_BITS}]);",
            f"  match opcode_space_of(record[7 .. 0] @ record[15 .. {16 - HEAD_BITS + 8}]) {{",
            *decode_arms,
            f"    None() => raise_event({self.events['default']}),",
            "  }",
            "}",
            "",
        ]

    def lines(self) -> list[str]:
        self.clauses: list[str] = []
        self.structs: list[str] = []
        self.matches: dict[str, list[tuple[str, str, str]]] = {}
        self.landings: list[tuple[OpcodeSpace, str]] = []
        self.required: dict[str, list[tuple[BitPattern, tuple[CpuidField, ...], str]]] = {}
        profiles = [line for profile in self.profiles() for line in self.profile_lines(profile)]
        forms = []
        for entity in self.spec.registry:
            if isinstance(entity, Instruction):
                for number, form in enumerate(entity.forms):
                    forms += self.form_lines(entity, number, form)
        spaces = [line for space in self.table.spaces for line in self.space_lines(space)]
        record = 8 * self.table.max_length
        return [
            f"type instruction_record_bits : Int = {record}",
            "type instruction_record = bits(instruction_record_bits)",
            "",
            "// The bytes from offset through offset + count - 1, little-endian.",
            "val record_payload : (instruction_record, int, {0, 8, 16, 32, 64}) -> bits(64)",
            "function record_payload(record, offset, bits) =",
            "  if bits == 0 then sail_zeros(64) else sail_zero_extend(slice(record, 8 * offset, bits), 64)",
            "",
            "// An extended descriptor of count bytes at offset, as a bit string from bit 7 of its first byte.",
            "val record_descriptor : (instruction_record, int, int) -> bits(16)",
            "function record_descriptor(record, offset, count) =",
            "  if count == 1 then sail_zero_extend(slice(record, 8 * offset, 8), 16)",
            "  else if count == 2 then slice(record, 8 * offset, 8) @ slice(record, 8 * offset + 8, 8)",
            "  else sail_zeros(16)",
            "",
            *self.ea_types(),
            *self.selector_lines,
            *profiles,
            *self.structs,
            "union instruction = {",
            *self.clauses,
            "}",
            "",
            *forms,
            *spaces,
            *self.top_lines(),
            *self.property_lines(),
        ]

    def property_lines(self) -> list[str]:
        """fetched_instruction: a decoded instruction and its encoded length. privilege_of(fetched): the Privilege of
        the instruction. repeat_allowed(body, rep): whether the Repeat field of the body allows it for REP (rep true) or
        for REPcc with another condition. landing_allowed(decoded): whether a fetch of the instruction passes the CFI
        landing check.
        """
        privileges, repeats = [], []
        for entity in self.spec.registry:
            if not isinstance(entity, Instruction):
                continue
            repeat = entity.repeat
            allowed = "false" if repeat is None or not repeat.rep else "true" if repeat.repcc_observes else "rep"
            for number, form in enumerate(entity.forms):
                pattern = f"{entity.identity}_FORM{number}" + ("(_)" if list(form.operands()) else "()")
                privileges.append(f"  {pattern} => PRIVILEGE_{entity.privilege.name},")
                repeats.append(f"  {pattern} => {allowed},")
        return [
            "// A decoded instruction and its encoded length in bytes.",
            "struct fetched_instruction = {decoded : instruction, bytes : int}",
            "",
            HELPER.format(area="Instructions"),
            "val privilege_of : fetched_instruction -> privilege",
            "function privilege_of(fetched) = match fetched.decoded {",
            *privileges,
            "}",
            "",
            HELPER.format(area="Repeat"),
            "val repeat_allowed : (fetched_instruction, bool) -> bool",
            "function repeat_allowed(body, rep) = match body.decoded {",
            *repeats,
            "}",
            "",
            *self.landing_lines(),
        ]

    def landing_lines(self) -> list[str]:
        """landing_allowed(record): whether the bytes of a fetched instruction are in the opcode space and have the
        fixed bits of an encoding of an instruction that passes the CFI landing check, before its decode.
        """
        lines, tests = [], []
        for number, (space, fixed) in enumerate(self.landings):
            name = f"landing_encoding_{number}"
            lines += [
                f"val {name} : instruction_record -> bool",
                f"function {name}(record) = {{",
                f"  let opcode : bits({8 * space.bytes}) = {_opcode(space.bytes)};",
                f"  match opcode_space_of(record[7 .. 0] @ record[15 .. {16 - HEAD_BITS + 8}]) {{",
                f"    Some(OPCODE_SPACE_{space.name}) => {fixed},",
                "    _ => false,",
                "  }",
                "}",
                "",
            ]
            tests.append(f"{name}(record)")
        return [
            *lines,
            "val landing_allowed : instruction_record -> bool",
            f"function landing_allowed(record) = {' | '.join(tests) or 'false'}",
            "",
        ]


def _opcode(count: int) -> str:
    return " @ ".join(f"record[{8 * index + 7} .. {8 * index}]" for index in range(count))


def execute(spec: IsaSpec, root: Path) -> str:
    """execute(instruction): the privilege check of the instruction's privilege, the checks that the extensions' Sail
    modules give for it, the effective addresses of the EA operands of the decoded form, in operand order, then the
    Sail function of the instruction with the decoded operands, as the Exception Order section of the Instruction
    Execution chapter and the Address Calculation section of the Effective Addresses chapter give. A form of an
    instruction without an instruction.sail, or whose operands do not give an argument of the function, stops the
    model. Before it come the functions that the extensions' Sail modules give after the Sail of every instruction.
    """
    builder = _Execute(spec, root)
    lines = ["// Generated from the declarations. Do not edit.", "", *cpuid.extension_functions(spec), *builder.lines()]
    return "\n".join(lines)


def _signature(text: str, name: str) -> list[tuple[str, str]]:
    """The parameters of the Sail function name in text, each with its type from the val line."""
    val = re.search(rf"^val\s+{re.escape(name)}\s*:(.*?)^function\s+{re.escape(name)}\s*\(([^)]*)\)", text, re.M | re.S)
    if val is None:
        raise LoadError(f"no val and function {name} in its {INSTRUCTION_FILE}")
    types = re.sub(r"^\s*forall[^.]*\.\s*", "", val.group(1).rsplit("->", 1)[0].strip())
    if types == "unit":
        types = ""
    if types.startswith("(") and types.endswith(")"):
        types = types[1:-1]
    parts, depth, current = [], 0, ""
    for char in types:
        if char == "," and depth == 0:
            parts.append(current.strip())
            current = ""
            continue
        depth += char in "({"
        depth -= char in ")}"
        current += char
    if current.strip():
        parts.append(current.strip())
    params = [param.strip() for param in val.group(2).split(",") if param.strip()]
    if len(params) != len(parts):
        raise LoadError(f"{name}: the function has {len(params)} parameters and its val {len(parts)} types")
    return list(zip(params, parts, strict=True))


class _Execute:
    def __init__(self, spec: IsaSpec, root: Path) -> None:
        self.spec = spec
        self.root = root
        self.decode = _Decode(spec, _opcode_table(spec))

    def lines(self) -> list[str]:
        arms = []
        for entity in self.spec.registry:
            if isinstance(entity, Instruction):
                file = self.root / beside(entity, INSTRUCTION_FILE)
                text = file.read_text() if file.is_file() else None
                for number, form in enumerate(entity.forms):
                    name = form_function(entity, form)
                    signature = _signature(text, name) if text is not None else None
                    arms += self.form_arm(entity, number, form, name, signature)
        return [
            *self.ea_lines(),
            "val execute : instruction -> unit",
            "function execute(executing) = match executing {",
            *arms,
            "}",
            "",
        ]

    def ea_lines(self) -> list[str]:
        profiles = self.decode.profiles()
        valued = {
            self.decode.form_name(form): f"ea_{form.kind}"
            for profile in profiles
            for form in profile.forms
            if f"ea_{form.kind}" in _declared(self.root / beside(profile, EA_FILE))
        }
        discards = [
            f"ea_discard_{profile.identity}"
            for profile in profiles
            if f"ea_discard_{profile.identity}" in _declared(self.root / beside(profile, EA_FILE))
        ]
        general = self.decode.register_type(self.decode.general())
        changes = f"list(({general}, bits(64)))"

        def amount(which: int) -> list[str]:
            return [
                f"    EA_PROFILE_{profile.identity} => ea_amount_{profile.update.amounts[which].name}(scale),"
                for profile in profiles
            ]

        return [
            "// The value of an EA operand at the width of its use: the value that ea_<kind> beside the profile of its",
            "// form gives, or else the memory at its address.",
            "val ea_value : forall 'n, 'n >= 0. (implicit('n), effective_address, address) -> operand('n)",
            "function ea_value(width, ea, location) = match ea.form {",
            *(f"  {name} => {function}(ea)," for name, function in valued.items()),
            "  _ => Memory(location),",
            "}",
            "",
            "// The value of an immediate operand at the width of its use.",
            "val immediate : forall 'n, 'n >= 0. (implicit('n), bits(64)) -> operand('n)",
            "function immediate(width, value) = Immediate(sail_mask(width, value))",
            "",
            "// One autoupdate: the register, then its value before the update.",
            f"val ea_update : ({general}, ea_update, int, {changes}) -> (bits(64), {changes})",
            "function ea_update(updated, update, amount, changed) = match update {",
            "  EA_UPDATE_NONE => (*updated, changed),",
            "  EA_UPDATE_POST_INC => {",
            "    let value = *updated;",
            "    (*updated) = value + get_slice_int(64, amount, 0);",
            "    (value, (updated, value) :: changed)",
            "  },",
            "  EA_UPDATE_PRE_DEC => {",
            "    let value = *updated;",
            "    (*updated) = value - get_slice_int(64, amount, 0);",
            "    (*updated, (updated, value) :: changed)",
            "  },",
            "}",
            "",
            "// The effective address: the base term, then the index term times the scale, then the payload, modulo",
            "// 2^64.",
            "// An autoupdate changes its register at once; changed gains the register with its value before the",
            "// update.",
            f"val ea_evaluate : (effective_address, int, {changes}) -> (bits(64), {changes})",
            "function ea_evaluate(ea, scale, changed) = {",
            "  let base_amount : int = match ea.profile {",
            *amount(0),
            "  };",
            "  let index_amount : int = match ea.profile {",
            *amount(1),
            "  };",
            "  let (base, after_base) : (bits(64), " + changes + ") = match ea.base {",
            "    Some(updated) => ea_update(updated, ea.base_update, base_amount, changed),",
            "    None() => (sail_zeros(64), changed),",
            "  };",
            "  let (index, after_index) : (bits(64), " + changes + ") = match ea.index {",
            "    Some(updated) => ea_update(updated, ea.index_update, index_amount, after_base),",
            "    None() => (sail_zeros(64), after_base),",
            "  };",
            "  (base + get_slice_int(64, unsigned(index) * scale, 0) + ea.payload, after_index)",
            "}",
            "",
            "// The value of an observed operand after the body, as the Repeat Condition section of the Repeated",
            "// Scalar Execution chapter gives, without an access of its own: the value of a register, or the bytes at",
            "// a memory location as the body left them, each through the query of its translation, which checks no",
            "// permission and changes no descriptor.",
            "val observed : forall 'n, operand_width('n). (implicit('n), operand('n)) -> bits('n)",
            "function observed(width, source) = match source {",
            "  Memory(location) => {",
            "    let 'bytes = byte_count(width);",
            "    assert('bytes > 0);",
            "    let linear = segment_linear_address(location, bytes);",
            "    var value : bits('n) = sail_zeros(width);",
            "    foreach (k from 0 to (bytes - 1)) {",
            "      match query_translation(linear_byte(linear, k)) {",
            "        Some(physical) => value = set_slice_bits(width, 8, value, 8 * k, physical_read_byte(physical)),",
            '        None() => assert(false, "a byte that the body accessed has a translation"),',
            "      }",
            "    };",
            "    value",
            "  },",
            "  _ => read(source),",
            "}",
            "",
            "// The registers of the changes take back their values before the instruction, the latest change first.",
            f"val ea_restore_registers : {changes} -> unit",
            "function ea_restore_registers(changed) = match changed {",
            "  [||] => (),",
            "  (restored, value) :: rest => {",
            "    (*restored) = value;",
            "    ea_restore_registers(rest)",
            "  },",
            "}",
            "",
            "// The end of an instruction that an event stops: the registers of the changes take back their values,",
            "// and the state that an operand evaluation of a profile keeps for the operation, which",
            "// ea_discard_<PROFILE> beside the profile discards, does not stay.",
            f"val ea_restore : {changes} -> unit",
            "function ea_restore(changed) = {",
            "  ea_restore_registers(changed);",
            *(f"  {hook}();" for hook in discards),
            "  ()",
            "}",
            "",
        ]

    def form_arm(
        self, instruction: Instruction, number: int, form: Form, name: str, signature: list[tuple[str, str]] | None
    ) -> list[str]:
        clause = f"{instruction.identity}_FORM{number}"
        operands = {operand.name: operand for operand in form.operands()}
        pattern = f"{clause}(ops)" if operands else f"{clause}()"
        unused = f"{clause}(_)" if operands else f"{clause}()"
        if signature is None:
            return [f'  {unused} => assert(false, "{instruction.name} has no {INSTRUCTION_FILE}"),']
        sizes = [operand for operand in form.operands() if isinstance(operand, SizeOperand)]
        if len(sizes) > 1:
            raise LoadError(f"{instruction.path}: a form with more than one size operand")
        missing = [param for param, _ in signature if param not in operands]
        # A form without a size operand whose sized operands are all relative targets has their width.
        widths = [param for param, kind in signature if param in missing and kind.startswith("int(")]
        relative = all(
            isinstance(operands[param], RelativeTargetOperand)
            for param, kind in signature
            if kind.startswith("operand(") and param in operands
        )
        width = RELATIVE_BITS if not sizes and missing == widths and len(widths) == 1 and relative else None
        if missing and width is None:
            return [f'  {unused} => assert(false, "{clause} gives no operand {", ".join(missing)}"),']
        if not sizes:
            return [f"  {pattern} => {{", *self.call(instruction, form, name, operands, signature, width), "  },"]
        size = sizes[0]
        arms = []
        for row in size.table.get().rows:
            bits = row.target.bytes * 8
            arms += [f"    {bits} => {{", *self.call(instruction, form, name, operands, signature, bits), "    },"]
        reserved = self.decode.events["reserved"]
        return [f"  {pattern} => match ops.{size.name} {{", *arms, f"    _ => raise_event({reserved}),", "  },"]

    def call(
        self,
        instruction: Instruction,
        form: Form,
        name: str,
        operands: dict[str, Operand],
        signature: list[tuple[str, str]],
        size: int | None,
    ) -> list[str]:
        general = self.decode.register_type(self.decode.general())
        lines = [
            f"      require_privilege(PRIVILEGE_{instruction.privilege.name});",
            *(f"      {check}" for check in cpuid.execute_checks(self.spec, instruction)),
            f"      let changed_0 : list(({general}, bits(64))) = [||];",
        ]
        latest = "changed_0"
        addresses = {}
        # The operands in syntax order, each with the state that the operands before it left (Operand Evaluation
        # section): an EA operand evaluates its address, and a register operand of the group that an autoupdate
        # changes takes its value before a later EA operand evaluates.
        written = [name.get() for name in form.syntax_order]
        evaluated = [*written, *(operand for operand in form.operands() if operand not in written)]
        updated = updated_group(self.spec).path
        before: dict[str, str] = {}
        for place, operand in enumerate(evaluated):
            if isinstance(operand, EaOperand) and operand.name in dict(signature):
                scale = self.scale(instruction, operand, size)
                lines.append(
                    f"      let (address_{operand.name}, changed_{operand.name}) ="
                    f" ea_evaluate(ops.{operand.name}, {scale}, {latest});"
                )
                latest = f"changed_{operand.name}"
                addresses[operand.name] = f"address_{operand.name}"
            elif operand.name in dict(signature) and any(
                isinstance(later, EaOperand) and later.name in dict(signature) for later in evaluated[place + 1 :]
            ):
                captured = self.before_update(operand, updated)
                if captured is not None:
                    lines.append(f"      let before_{operand.name} = {captured[0]};")
                    before[operand.name] = captured[1].format(
                        value=f"ops.{operand.name}", before=f"before_{operand.name}"
                    )
        # The explicit_operand of each operand that can address memory: its number among the explicit operands and
        # among those that can address memory, in syntax order.
        addressing = [operand for operand in written if isinstance(operand, AddressingMixin)]
        numbers = {
            operand.name: f"struct {{operand = {written.index(operand)}, memory_operand = {addressing.index(operand)}}}"
            for operand in addressing
        }
        values = {
            param: str(size)
            if param not in operands
            else before.get(param, self.argument(operands[param], kind, size, addresses, numbers))
            for param, kind in signature
        }
        observes = instruction.repeat.repcc_observes if instruction.repeat is not None else None
        observed = []
        if isinstance(observes, LocalName) and observes.name in values:
            # Each type variable takes the value that this arm passes for the parameter of type int('<variable>').
            widths = {kind[4:-1]: values[param] for param, kind in signature if kind.startswith("int('")}
            typed = re.sub(r"'[A-Za-z_]+", lambda found: widths[found.group(0)], dict(signature)[observes.name])
            observed.append(f"      if repeating() then repeat_observe(observed({values[observes.name]} : {typed}));")
        return [
            *lines,
            f"      try {name}({', '.join(values.values())}) catch {{",
            f"        raised => {{ ea_restore({latest}); throw(raised) }}",
            "      };",
            *observed,
            "      ()",
        ]

    def before_update(self, operand: Operand, updated: str) -> tuple[str, str] | None:
        """For a register or register pair operand of the group that an EA autoupdate changes: the Sail value of the
        operand now, and the argument that holds it, with {value} for the operand's field and {before} for the value.
        None for another operand.
        """
        if isinstance(operand, RegisterPairOperand) and operand.group.get().path == updated:
            group = operand.group.get().identity
            return (
                f"{{ let (first, second) = ops.{operand.name}; *second @ *first }}",
                f"{{{{ let (first, second) = {{value}}; {group}_PAIR_BEFORE_UPDATE(first, second, {{before}}) }}}}",
            )
        if isinstance(operand, RegisterOperand):
            group = operand.group.get()
        elif isinstance(operand, FixedRegisterOperand):
            group = _group(self.spec, operand.target.get())
        else:
            return None
        if group.path != updated:
            return None
        return (
            f"{{ let selected = ops.{operand.name}; *selected }}",
            f"{group.identity}_BEFORE_UPDATE({{value}}, {{before}})",
        )

    def scale(self, instruction: Instruction, operand: EaOperand, size: int | None) -> str:
        """The interpretation width of an EA operand in bytes, as a Sail expression. A register of a group whose width
        rule follows the implementation gives the width that the rule gives when the instruction executes.
        """
        width = operand.width
        if isinstance(width, LocalName):
            target = width.get()
            if isinstance(target, SizeOperand) and size is not None:
                return str(size // 8)
            if isinstance(target, FixedSizeOperand):
                return str(target.size.get().bytes)
            if (
                isinstance(target, RegisterPairOperand)
                and target.width is not None
                and not isinstance(target.width, LocalName)
            ):
                return str(2 * target.width.get().bytes)
            if isinstance(target, RegisterOperand) and isinstance(target.group.get().width, str):
                rule = self.spec.width_rules[target.group.get().width]
                return f"byte_count({rule.sail_bits()})"
            raise LoadError(f"{instruction.path}: no scale for the width {width.name} of {operand.name}")
        return str(width.get().bytes)

    def argument(
        self, operand: Operand, kind: str, size: int | None, addresses: dict[str, str], numbers: dict[str, str]
    ) -> str:
        value = f"ops.{operand.name}"
        given = cpuid.operand_argument(self.spec, operand, "ops", numbers.get(operand.name))
        if given is not None:
            return given
        if kind.startswith("int("):
            if isinstance(operand, SizeOperand) and size is not None:
                return str(size)
            if isinstance(operand, FixedSizeOperand):
                return str(operand.size.get().bytes * 8)
            return value
        if isinstance(operand, EaOperand):
            location = (
                f"struct {{segment = {value}.segment, offset = {addresses[operand.name]},"
                f" explicit = Some({numbers[operand.name]} : explicit_operand)}} : address"
            )
            if kind == "address":
                return f"({location})"
            if kind.startswith("operand("):
                return f"ea_value({value}, ({location}))"
        if kind.startswith("operand("):
            if isinstance(operand, RegisterPairOperand):
                return f"{operand.group.get().identity}_PAIR({value})"
            if isinstance(operand, (RegisterOperand, FixedRegisterOperand)):
                group = (
                    operand.group.get()
                    if isinstance(operand, RegisterOperand)
                    else _group(self.spec, operand.target.get())
                )
                return f"{group.identity}({value})"
            if isinstance(operand, RelativeTargetOperand):
                return f"Relative({value})"
            if isinstance(operand, NumberMixin):
                return f"immediate({value})"
            if isinstance(operand, FixedImmediateOperand):
                return f"immediate(get_slice_int(64, {value}, 0))"
            raise LoadError(f"{operand.name}: no operand argument for the kind {type(operand).__name__}")
        return value
