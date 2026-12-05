"""The instruction records: one for each variant of each form and each spelling of its mnemonic, with the header
bits, the operands, and what the target's flags say about the record.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass

from bedrock.declaration.error import LoadError
from bedrock.instruction import Instruction
from bedrock.instruction.encoding import InstructionRecord
from bedrock.instruction.form import InstructionForm
from bedrock.instruction.operand import Operand, Place
from bedrock.instruction.operand.ea import EaOperand
from bedrock.instruction.operand.fixed.size import FixedSizeOperand
from bedrock.instruction.operand.register import RegisterOperand
from bedrock.instruction.operand.size import SizeOperand
from bedrock.instruction.operand.table import TableOperand
from bedrock.instruction.syntax import SyntaxPlace, form_spellings
from bedrock.size import BYTE, Size
from bedrock.specification import Isa
from bedrock.tablegen.cpuid.field.predicate import Features
from bedrock.tablegen.declaration.entity import identifier
from bedrock.tablegen.instruction.operand import Context, OperandRecords, field_name, kind

# The machine operands of one EA operand in the target.
_EA_PARTS = 6
# The target's flags hold up to four EA operands and four payloads, each by its machine operand index (5 bits), and
# _EMPTY_SLOT in a slot that holds none.
_SLOTS = 4
_EMPTY_SLOT = 31
_EA_SLOT_BITS = 5
_PAYLOAD_SLOT_BITS = 8
_PAYLOAD_LOG2_BYTES_SHIFT = 5
_PAYLOAD_SIGNED_SHIFT = 7
# The kinds of the target's operand relations.
_OVERLAP = 0
_SUM = 1


@dataclass(frozen=True)
class HeaderLet:
    """Header bits `high`..`low`: either bits `top`..`bottom` (or all, when `whole`) of the field `field`, or the
    constant `bits`.
    """

    high: int
    low: int
    field: str | None
    top: int
    bottom: int
    whole: bool
    bits: str


@dataclass(frozen=True)
class Field:
    bits: int
    name: str


@dataclass(frozen=True)
class Entry:
    """An `ins` entry: an operand record and the field that holds it."""

    record: str
    field: str


@dataclass(frozen=True)
class Record:
    name: str
    header_bits: int
    entries: tuple[Entry, ...]
    asm: str
    fields: tuple[Field, ...]
    lets: tuple[HeaderLet, ...]
    ea_operands: int
    payloads: int
    has_length: bool
    rep_eligible: bool
    repcc_eligible: bool
    body_requires: tuple[int, ...]
    predicates: tuple[str, ...]


@dataclass(frozen=True)
class Relation:
    record: str
    kind: int
    left: int
    right: int
    limit: int


@dataclass(frozen=True)
class Alias:
    spelling: str
    target: str


@dataclass(frozen=True)
class HeaderClass:
    bits: int
    bytes: int


@dataclass(frozen=True)
class Instructions:
    header_classes: tuple[HeaderClass, ...]
    records: tuple[Record, ...]
    relations: tuple[Relation, ...]
    aliases: tuple[Alias, ...]


@dataclass(frozen=True)
class _Bit:
    """One header bit: a constant (`?` for one the encoding leaves open), or bit `number` of operand `operand`."""

    constant: str | None
    operand: str | None = None
    number: int = 0


def _header(encoding: InstructionRecord, values: Mapping[str, int]) -> list[_Bit]:
    bits: list[_Bit] = []
    for position, bit in enumerate(encoding.space.framing.bits + encoding.encoding.bits):
        found = next((f for f in encoding.fields if f.site.start <= position < f.site.start + f.site.bits), None)
        if found is None:
            bits.append(_Bit(bit if bit in "01" else "?"))
            continue
        number = found.site.start + found.site.bits - 1 - position
        value = values.get(found.operand.name)
        bits.append(_Bit(None, found.operand.name, number) if value is None else _Bit(str((value >> number) & 1)))
    return bits


def _lets(header: list[_Bit], widths: Mapping[str, int]) -> tuple[HeaderLet, ...]:
    """The header as runs: of one operand's consecutive bits, or of constants. Open bits get no `let`."""
    lets: list[HeaderLet] = []
    start = 0
    while start < len(header):
        first = header[start]
        end = start + 1
        if first.operand is None:
            while (
                end < len(header)
                and header[end].operand is None
                and (header[end].constant == "?") == (first.constant == "?")
            ):
                end += 1
        else:
            while (
                end < len(header)
                and header[end].operand == first.operand
                and header[end].number == header[end - 1].number - 1
            ):
                end += 1
        high, low = len(header) - 1 - start, len(header) - end
        if first.operand is not None:
            top, bottom = first.number, header[end - 1].number
            whole = top == widths[first.operand] - 1 and bottom == 0
            lets.append(HeaderLet(high, low, field_name(first.operand), top, bottom, whole, ""))
        elif first.constant != "?":
            lets.append(
                HeaderLet(high, low, None, 0, 0, True, "".join(bit.constant or "" for bit in header[start:end]))
            )
        start = end
    return tuple(lets)


def _positions(listed: list[Operand]) -> tuple[dict[str, int], int]:
    """The machine operand index of each listed operand, and how many machine operands they take."""
    positions: dict[str, int] = {}
    position = 0
    for operand in listed:
        positions[operand.name] = position
        position += _EA_PARTS if isinstance(operand, EaOperand) else 1
    return positions, position


def _flags(encoding: InstructionRecord, listed: list[Operand], where: str) -> tuple[int, int]:
    """The target's flags of the EA operands and of the payloads of the record."""
    positions, count = _positions(listed)
    eas = [positions[found.operand.name] for found in encoding.eas]
    payloads = [
        positions[payload.operand.name]
        | (((payload.bits // BYTE).bit_length() - 1) << _PAYLOAD_LOG2_BYTES_SHIFT)
        | (int(payload.operand.value_signed()) << _PAYLOAD_SIGNED_SHIFT)
        for payload in encoding.payloads
    ]
    if len(eas) > _SLOTS or len(payloads) > _SLOTS or count > _EMPTY_SLOT:
        raise LoadError(f"{where}: the payload order of the form does not fit the target's flags")
    slots = range(_SLOTS)
    return (
        sum((eas[slot] if slot < len(eas) else _EMPTY_SLOT) << (_EA_SLOT_BITS * slot) for slot in slots),
        sum((payloads[slot] if slot < len(payloads) else _EMPTY_SLOT) << (_PAYLOAD_SLOT_BITS * slot) for slot in slots),
    )


def _registers(form: InstructionForm, operand: Operand) -> list[RegisterOperand]:
    fields = list(form.fields.values())
    return [
        part
        for part in kind(operand).parts(operand)
        if isinstance(part, RegisterOperand) and any(field is part for field in fields)
    ]


def _relations(
    record: str, form: InstructionForm, listed: list[Operand], size: Size | None, where: str
) -> list[Relation]:
    positions, _ = _positions(listed)
    relations: list[Relation] = []
    for overlap in form.overlaps:
        first, second = (form.operands_by_name[name] for name in overlap.operands)
        pairs = [
            (a, b)
            for a in _registers(form, first)
            for b in _registers(form, second)
            if a.group.target is b.group.target
        ]
        if not pairs:
            raise LoadError(f"{where}: an overlap of {first.name} and {second.name} needs register fields of one group")
        relations += [Relation(record, _OVERLAP, positions[a.name], positions[b.name], 0) for a, b in pairs]
    for limit in form.sums:
        if size is None:
            raise LoadError(f"{where}: the sum of {limit.operands} has no operation size")
        first, second = (form.operands_by_name[name] for name in limit.operands)
        relations.append(Relation(record, _SUM, positions[first.name], positions[second.name], size.bits))
    return relations


def _choice_names(form: InstructionForm, values: Mapping[str, int], size: Size | None) -> list[str]:
    """The names of the size and of the table values that the mnemonic spells, in the form's operand order."""
    names: list[str] = []
    for operand in form.operands_by_name.values():
        if isinstance(operand, (SizeOperand, FixedSizeOperand)):
            assert size is not None
            names.append(identifier(size.identity))
        elif isinstance(operand, TableOperand) and operand.syntax_place != SyntaxPlace.LIST:
            row = next(row for row in operand.table.target.rows if row.value == values[operand.name])
            names.append(identifier(row.names()[0]))
    return names


def _record(
    isa: Isa,
    instruction: Instruction,
    form_index: int,
    variant_index: int,
    context: Context,
    mnemonic: str,
    predicates: tuple[str, ...],
) -> tuple[Record, list[Relation]]:
    form, encoding = context.form, context.encoding
    written: list[str] = []
    entries: list[tuple[str, Operand]] = []
    for name in form.syntax_order:
        text, parts = kind(form.operands_by_name[name]).written(form.operands_by_name[name], context)
        written.append(text)
        entries += parts
    listed = [operand for _, operand in entries]
    placed = {operand.name for operand in listed} | set(form.syntax_order) | set(context.values)
    if context.size is not None:
        placed |= {
            name
            for name, operand in form.operands_by_name.items()
            if isinstance(operand, (SizeOperand, FixedSizeOperand))
        }
    for operand in form.operands_by_name.values():
        if operand.name not in placed:
            raise LoadError(
                f"{context.where}: the TableGen generator has no place for {operand.name}, which is not listed"
            )
    widths = form.widths(context.variant)
    ea_operands, payloads = _flags(encoding, listed, context.where)
    header = _header(encoding, context.values)
    name = "_".join(
        [identifier(instruction.identity), str(form_index), str(variant_index)]
        + _choice_names(form, context.values, context.size)
    )
    record = Record(
        name=name,
        header_bits=len(header),
        entries=tuple(Entry(operand_record, field_name(operand.name)) for operand_record, operand in entries),
        asm=mnemonic + (" " + ", ".join(written) if written else ""),
        fields=tuple(
            Field(widths[operand.name] if context.place(operand) is Place.FIELD else 0, field_name(operand.name))
            for operand in listed
        ),
        lets=_lets(header, widths),
        ea_operands=ea_operands,
        payloads=payloads,
        has_length=isa.opcode_space().extended(encoding.space),
        rep_eligible=instruction.repeat is not None and instruction.repeat.rep,
        repcc_eligible=instruction.repeat is not None and instruction.repeat.repcc_observes is not None,
        body_requires=tuple(
            required for operand in listed if (required := kind(operand).body_requires(operand, context)) is not None
        ),
        predicates=predicates,
    )
    return record, _relations(name, form, listed, context.size, context.where)


def instructions(isa: Isa, records: OperandRecords, features: Features) -> Instructions:
    """The instruction records of `isa`. The operand records they use go into `records`."""
    found: list[Record] = []
    relations: list[Relation] = []
    aliases: dict[str, str] = {}
    for instruction in isa.instructions():
        unit = isa.unit_of(instruction)
        for form_index, form in enumerate(instruction.forms):
            predicates = tuple(
                features.of(field).predicate for field in form.all_required_cpuid(unit, instruction.required_cpuid)
            )
            for variant_index, variant in enumerate(form.variants):
                where = f"{instruction.path} form {form_index} variant {variant_index}"
                spelled = form_spellings(
                    instruction.name, instruction.aliases, form.operands_by_name, where, form.widths(variant)
                )
                for size, spellings in spelled:
                    by_values: dict[tuple[tuple[str, int], ...], list[str]] = {}
                    for spelling, values in spellings.items():
                        by_values.setdefault(tuple(sorted(values.items())), []).append(spelling)
                    for chosen, names in by_values.items():
                        context = Context(
                            address_bits=isa.address_bits,
                            instruction=instruction,
                            form=form,
                            variant=variant,
                            encoding=form.record(variant),
                            values=dict(chosen),
                            size=size,
                            records=records,
                            where=where,
                        )
                        record, related = _record(
                            isa, instruction, form_index, variant_index, context, names[0], predicates
                        )
                        found.append(record)
                        relations += related
                        aliases.update((alias, names[0]) for alias in names[1:])
    return Instructions(
        header_classes=tuple(
            HeaderClass(bits, bits // BYTE) for bits in sorted({record.header_bits for record in found})
        ),
        records=tuple(found),
        relations=tuple(relations),
        aliases=tuple(Alias(spelling, target) for spelling, target in sorted(aliases.items())),
    )
