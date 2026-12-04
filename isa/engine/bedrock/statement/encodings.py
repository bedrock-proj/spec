"""The encodings of the instructions and the lines of assembler source each takes (Assembly Length section).

An encoding is a form, one of its variants at one operation size, and for the operands a way to write them: an EA form
and payload width for each EA operand, a register, a value. A template is the variant at a size; it keeps the ways of
each group of adjacent operands apart, since the length of an encoding adds the bytes of each group. Operands that an
operand relation ties together are one group.
"""

from __future__ import annotations

from collections.abc import Iterator, Mapping, Sequence
from dataclasses import dataclass, field
from functools import cached_property
from itertools import product

from bedrock.cpuid.field import CpuidField
from bedrock.instruction import Instruction
from bedrock.instruction.form import Form, FormVariant
from bedrock.instruction.kind import form_requirements
from bedrock.instruction.operand import Operand
from bedrock.instruction.operand.fixed_size import FixedSizeOperand
from bedrock.instruction.operand.size import SizeOperand
from bedrock.instruction.operand_sum import OperandSum
from bedrock.instruction.overlap import Overlap
from bedrock.loader.registry import Registry
from bedrock.notation import SyntaxPlace
from bedrock.opcode_space.table import OpcodeSpaceTable
from bedrock.size import Size
from bedrock.statement.line import Box, Hole, Part, Token, axes, shape
from bedrock.statement.operand import spelled
from bedrock.statement.spelled import EaEncoding, Spelled, Writing
from bedrock.statement.value import Integers, Names, Values
from bedrock.table_values import TableValuesMixin
from bedrock.unit import extensions

SEPARATOR = Token(",")
# An extension's part of the assembler: isa/extensions/<dir>/engine/bedrock/<dir>/statement.py, which registers how a
# line writes the operand kinds and EA form kinds that the extension adds.
ENGINE_PART = "statement"
# The character before the name of a table value that a spelling writes after the mnemonic.
MARKS = {SyntaxPlace.SUFFIX: ".", SyntaxPlace.ORDER: "/"}


@dataclass(frozen=True, eq=False)
class Way:
    """One way to write a group of adjacent operands: its parts and the EA encoding it chooses for each EA operand of
    the group; bytes is what those add after the opcode space. positions is the shape of each operand of the group.
    """

    parts: tuple[Part, ...]
    eas: tuple[EaEncoding, ...]
    bytes: int = field(init=False)
    shape: tuple[str, ...] = field(init=False)
    positions: tuple[tuple[str, ...], ...] = field(init=False)
    values: tuple[Values, ...] = field(init=False)

    def __post_init__(self) -> None:
        found = shape(self.parts)
        positions: list[tuple[str, ...]] = [()]
        for item in found:
            if item == SEPARATOR.text:
                positions.append(())
            else:
                positions[-1] += (item,)
        object.__setattr__(self, "bytes", sum(ea.bytes for ea in self.eas))
        object.__setattr__(self, "shape", found)
        object.__setattr__(self, "positions", tuple(positions))
        object.__setattr__(self, "values", axes(self.parts))

    @property
    def choices(self) -> tuple[str, ...]:
        """What it chooses: each EA form and its payload."""
        return tuple(ea.describe() for ea in self.eas)


@dataclass(frozen=True, eq=False)
class Template:
    """A variant of a form at one operation size. spellings gives each spelling of the mnemonic with its suffixes and
    the value it selects for each operand that it writes, by the operand's name. base is the opcode space and the
    payloads of the form; lengths are the encoded lengths that the length field of its opcode space gives (none
    without one); groups lists the ways of each group of operands, in syntax order.
    """

    instruction: Instruction
    form: int
    variant: FormVariant
    size: Size | None
    spellings: Mapping[str, Mapping[str, int]]
    base: int
    lengths: frozenset[int]
    requirements: tuple[CpuidField, ...]
    payloads: tuple[str, ...]
    groups: tuple[tuple[Way, ...], ...]

    @cached_property
    def required(self) -> frozenset[str]:
        """The paths of the CPUID fields the form needs."""
        return frozenset(needed.path for needed in self.requirements)

    @property
    def extended(self) -> bool:
        """The opcode space has the length field, so a length request can lengthen the encoding."""
        return bool(self.lengths)

    @property
    def positions(self) -> int:
        return sum(len(group[0].positions) for group in self.groups if group)


# A value that a line gives a place: a register name, an integer (the bits of an extension's literal included), an
# expression with a value the assembler does not know, or an instruction statement.
type Bound = str | int | Symbol | Body


@dataclass(frozen=True)
class Symbol:
    """An expression with a value the assembler does not know: its text and the terms that name symbols."""

    text: str
    terms: tuple[str, ...]


@dataclass(frozen=True)
class Body:
    """An instruction statement that a line writes in parentheses, without them."""

    line: str


@dataclass(frozen=True)
class Encoding:
    """A template with a way for each group: one encoding, and the box of the lines it takes. bound gives, for the
    encoding of one line, the value of each place of each way.
    """

    template: Template
    ways: tuple[Way, ...]
    bound: tuple[tuple[Bound, ...], ...] = ()
    length: int = field(init=False)
    values: tuple[Values, ...] = field(init=False)

    def __post_init__(self) -> None:
        object.__setattr__(self, "length", self.template.base + sum(way.bytes for way in self.ways))
        object.__setattr__(self, "values", tuple(value for way in self.ways for value in way.values))

    def box(self) -> Box:
        parts: list[Part] = []
        for index, way in enumerate(self.ways):
            parts += ([SEPARATOR] if index else []) + list(way.parts)
        return Box.of(frozenset(self.template.spellings), parts)

    def describe(self) -> str:
        """The instruction, the form, the variant bits, what the ways choose, the payloads of the form, the required
        length and the extensions the form needs.
        """
        template = self.template
        items = [f"{template.instruction.name} form {template.form} {template.variant.encoding.text}"]
        items += [choice for way in self.ways for choice in way.choices] + list(template.payloads)
        needs = sorted(needed.name for needed in template.requirements)
        return ", ".join(items) + f"; {self.length} bytes" + (f"; needs {' '.join(needs)}" if needs else "")


def templates(registry: Registry) -> list[Template]:
    """The templates of every instruction in the registry. Needs resolved references."""
    for unit in extensions(registry):
        unit.engine_module(ENGINE_PART)
    table = registry.one(OpcodeSpaceTable)
    found: list[Template] = []
    memo = _Memo()
    for instruction in registry.all(Instruction):
        for index, form in enumerate(instruction.forms):
            found += _form(registry, table, instruction, index, form, memo)
    return found


@dataclass
class _Memo:
    """The ways already made: the forms, variants and sizes often write an operand, and so a group, the same way.
    spelled keeps each list it gives alive, so a group made from those lists is found again by their ids.
    """

    spelled: dict[object, Sequence[Spelled]] = field(default_factory=dict)
    grouped: dict[object, tuple[Way, ...]] = field(default_factory=dict)


def _form(
    registry: Registry, table: OpcodeSpaceTable, instruction: Instruction, index: int, form: Form, memo: _Memo
) -> Iterator[Template]:
    where = f"{instruction.path} form {index}"
    space = form.opcode_space.get()
    requirements = form_requirements(registry, instruction, form)
    payload = frozenset(operand.name for operand in form.payload)
    listed = [name.get() for name in form.syntax_order]
    spans = _spans(form, listed)
    for variant in form.variants:
        bits = form.widths(variant)
        allowed = {
            operand.name: operand.field_values(letter, bits[operand.name], where)
            for letter, operand in form.fields.labelled()
        }
        allowed.update(
            {operand.name: operand.field_values(operand.name, bits[operand.name], where) for operand in form.payload}
        )
        trailing = tuple(f"<{operand.notation(variant.bits[operand.name])}>" for operand in form.payload)
        for size, spellings in _spellings(instruction, form, where):
            writing = Writing(bits, payload, allowed, size.bits if size is not None else None, where)
            ways: list[Sequence[Spelled]] = []
            for operand in listed:
                key = _written(operand, writing)
                if key not in memo.spelled:
                    memo.spelled[key] = spelled(operand, writing)
                ways.append(memo.spelled[key])
            groups: list[tuple[Way, ...]] = []
            for start, end in spans:
                related = bool(form.overlaps or form.sums) and end > start
                key = (*map(id, ways[start : end + 1]), (id(form), writing.size) if related else None)
                if key not in memo.grouped:
                    memo.grouped[key] = _group(form, writing, ways[start : end + 1])
                groups.append(memo.grouped[key])
            yield Template(
                instruction,
                index,
                variant,
                size,
                spellings,
                form.record(variant).base_length,
                table.lengths(space),
                requirements,
                trailing,
                tuple(groups),
            )


def _written(operand: Operand, writing: Writing) -> tuple[object, ...]:
    """What the way an operand is written depends on: the operand, the operation size, and the bits and values of the
    operand and of each operand written inside it.
    """
    names = [operand.name, *(part.name for part in operand.parts)]
    return (
        id(operand),
        writing.size,
        *((writing.bits.get(name), writing.allowed.get(name), name in writing.payload) for name in names),
    )


def _spans(form: Form, listed: Sequence[Operand]) -> list[tuple[int, int]]:
    """The first and last syntax position of each group: positions an operand relation names, with those between
    them, are one group; every other position is its own.
    """

    def position(name: str) -> int:
        return next(
            index
            for index, operand in enumerate(listed)
            if operand.name == name or name in {part.name for part in operand.parts}
        )

    spans = [(index, index) for index in range(len(listed))]
    relations: list[Overlap | OperandSum] = [*form.overlaps, *form.sums]
    for relation in relations:
        first, last = sorted(position(name.name) for name in relation.operands)
        merged = [span for span in spans if span[1] < first or span[0] > last]
        inside = [span for span in spans if span not in merged]
        merged.append((min(span[0] for span in inside), max(span[1] for span in inside)))
        spans = sorted(merged)
    return spans


def _group(form: Form, writing: Writing, positions: Sequence[Sequence[Spelled]]) -> tuple[Way, ...]:
    """The ways of a group: each choice of a way for each position, narrowed by the form's operand relations."""
    found: list[Way] = []
    for chosen in product(*positions):
        parts: list[Part] = []
        for index, written in enumerate(chosen):
            parts += ([SEPARATOR] if index else []) + list(written.parts)
        eas = tuple(written.ea for written in chosen if written.ea is not None)
        found += [Way(line, eas) for line in _related(form, writing, tuple(parts))]
    return tuple(found)


def _spellings(
    instruction: Instruction, form: Form, where: str
) -> Iterator[tuple[Size | None, dict[str, dict[str, int]]]]:
    """For each operation size of the form, the mnemonic spellings with their suffixes, in the order of the form's
    operands (Assembler Syntax section), each with the value it selects for each operand that it writes.
    """
    selector = next((operand for operand in form.operands() if isinstance(operand, SizeOperand)), None)
    fixed = next((operand for operand in form.operands() if isinstance(operand, FixedSizeOperand)), None)
    if selector is not None:
        names = set(selector.allowed_names(where))
        sizes: list[Size | None] = [row.target for row in selector.table.get().rows if row.target.name in names]
    else:
        sizes = [fixed.size.get() if fixed is not None else None]
    for size in sizes:
        # Each piece is the suffix text with the value it selects, by the operand's name.
        pieces: list[list[tuple[str, dict[str, int]]]] = []
        for operand in form.operands():
            if operand.sets_size:
                assert size is not None
                value = (
                    {operand.name: operand.table.get().values[size.name]} if isinstance(operand, SizeOperand) else {}
                )
                pieces.append([("." + size.name, value)])
            elif isinstance(operand, TableValuesMixin) and operand.syntax_place in MARKS:
                mark, values = MARKS[operand.syntax_place], operand.table.get().values
                pieces.append([(mark + name, {operand.name: values[name]}) for name in operand.allowed_names(where)])
        spellings = {
            mnemonic + "".join(text for text, _ in chosen): mnemonic_values
            | {name: value for _, values in chosen for name, value in values.items()}
            for mnemonic, mnemonic_values in instruction.spellings(form, where).items()
            for chosen in product(*pieces)
        }
        yield size, spellings


def _related(form: Form, writing: Writing, line: tuple[Part, ...]) -> list[tuple[Part, ...]]:
    """The line narrowed to the lines that the form's operand relations allow (Operand overlap and Operand sum)."""
    owners = {owner for part in line if isinstance(part, Hole) for owner in part.owners}
    lines = [line]
    for overlap in form.overlaps:
        if {name.name for name in overlap.operands} <= owners:
            lines = [narrowed for item in lines for narrowed in _apart(overlap, item)]
    for limit in form.sums:
        first, second = (name.name for name in limit.operands)
        if {first, second} <= owners:
            assert writing.size is not None, f"{writing.where}: an operand sum needs the operation size"
            bits = writing.bits[first]
            lines = [narrowed for item in lines for narrowed in _below(first, second, writing.size, bits, item)]
    return lines


def _apart(overlap: Overlap, line: tuple[Part, ...]) -> list[tuple[Part, ...]]:
    """The line without the lines in which the two operands name the same register: each name of the first operand
    that names a register the second can name is split off with the second operand's names that do not; the other
    names of the first stay together.
    """
    first, second = (name.name for name in overlap.operands)
    pairs = [
        (left, right)
        for left, found in enumerate(line)
        if isinstance(found, Hole) and isinstance(found.values, Names) and first in found.owners
        for right, other in enumerate(line)
        if isinstance(other, Hole) and isinstance(other.values, Names) and second in other.owners
    ]
    pending = [line]
    for left, right in pairs:
        split: list[tuple[Part, ...]] = []
        for item in pending:
            hole, other = item[left], item[right]
            assert isinstance(hole, Hole) and isinstance(hole.values, Names)
            assert isinstance(other, Hole) and isinstance(other.values, Names)
            reachable = frozenset().union(*(other.registers.get(name, frozenset()) for name in other.values.names))
            clear = frozenset(
                name for name in hole.values.names if not hole.registers.get(name, frozenset()) & reachable
            )
            if clear:
                narrowed = list(item)
                narrowed[left] = hole.taking(Names(clear))
                split.append(tuple(narrowed))
            for name in sorted(hole.values.names - clear):
                selected = hole.registers.get(name, frozenset())
                kept = frozenset(
                    found for found in other.values.names if not other.registers.get(found, frozenset()) & selected
                )
                if kept:
                    narrowed = list(item)
                    narrowed[left] = hole.taking(Names(frozenset({name})))
                    narrowed[right] = other.taking(Names(kept))
                    split.append(tuple(narrowed))
        pending = split
    return pending


def _below(first: str, second: str, size: int, bits: int, line: tuple[Part, ...]) -> Iterator[tuple[Part, ...]]:
    """The line split by each value of the first operand, with the second operand below size minus the field value of
    the first.
    """
    (left,) = [index for index, found in enumerate(line) if isinstance(found, Hole) and first in found.owners]
    (right,) = [index for index, found in enumerate(line) if isinstance(found, Hole) and second in found.owners]
    hole, other = line[left], line[right]
    assert isinstance(hole, Hole) and isinstance(hole.values, Integers)
    assert isinstance(other, Hole) and isinstance(other.values, Integers)
    for low, high in hole.values.intervals:
        for value in range(low, high + 1):
            kept = other.values & Integers.of([(0, size - value % (1 << bits) - 1)])
            if kept:
                narrowed = list(line)
                narrowed[left] = hole.taking(Integers.point(value))
                narrowed[right] = other.taking(kept)
                yield tuple(narrowed)
