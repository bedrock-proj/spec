"""Encoding template construction, shortest-encoding selection, and tie detection (D7, D9, U-279..U-281)."""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterator, Mapping, Sequence
from dataclasses import dataclass, field, replace
from functools import cached_property
from itertools import product
from types import MappingProxyType
from typing import Any

from bedrock.assembler.expression import (
    Integers,
    Names,
    Statements,
    SymbolExpr,
    TokenValues,
    Unknown,
    Values,
    eval_expression,
    field_integers,
)
from bedrock.assembler.extension import (
    AssemblerExtension,
    Destination,
    EaEncoding,
    EaWriting,
    Hole,
    Part,
    SpellContext,
    Spelled,
    ToEa,
    Token,
    ToOperand,
    Writing,
    load_assembler_extensions,
)
from bedrock.assembler.statement import (
    AddressSyntax,
    ExpressionSyntax,
    FloatLiteral,
    NameToken,
    NestedStatement,
    OperandSyntax,
    PunctToken,
    Statement,
    SyntaxToken,
    with_length,
)
from bedrock.cpuid.field.predicate import PredicateField
from bedrock.declaration.error import LoadError
from bedrock.declaration.path import Path
from bedrock.ea.address import Address, FieldRegister, FixedRegister, RegisterField, Update
from bedrock.ea.form import Form as EaForm
from bedrock.ea.form import extended as ea_extended
from bedrock.ea.form.compact import CompactEncoding
from bedrock.ea.form.compact import escape as ea_escape
from bedrock.ea.form.compact import immediate as ea_immediate
from bedrock.ea.form.compact import memory as ea_memory
from bedrock.ea.profile import Profile
from bedrock.instruction import Instruction
from bedrock.instruction.encoding import EaChoice
from bedrock.instruction.form import InstructionForm, Variant
from bedrock.instruction.operand import Operand, Scale, ScaleBytes, ScaleGroup
from bedrock.instruction.operand import control_register as op_cr
from bedrock.instruction.operand import cpuid_index as op_cpuid
from bedrock.instruction.operand import ea as op_ea
from bedrock.instruction.operand import immediate as op_imm
from bedrock.instruction.operand import next as op_next
from bedrock.instruction.operand import register as op_reg
from bedrock.instruction.operand import relative_target as op_rel
from bedrock.instruction.operand import table as op_table
from bedrock.instruction.operand.fixed.immediate import FixedImmediateOperand
from bedrock.instruction.operand.fixed.register import FixedRegisterOperand
from bedrock.instruction.restriction import OverlapRestriction, SumRestriction
from bedrock.instruction.syntax import form_spellings
from bedrock.opcode_space import Space
from bedrock.register.group import RegisterGroup
from bedrock.register.width import WidthRule
from bedrock.role import Role
from bedrock.size import Size
from bedrock.specification import Isa

_SEPARATOR = Token(",")
_SPACED = frozenset({"+", "*"})
_EXPRESSION_SHAPE = f"<{Integers.__name__}>"

type BodyOrValue = str | int | SymbolExpr | Body
type Bound = BodyOrValue


@dataclass(frozen=True)
class Body:
    """Nested parenthesized instruction statement parsed for `REPcc`."""

    statement: Statement


def _axes(parts: Sequence[Part]) -> tuple[Values, ...]:
    return tuple(val for part in parts if isinstance(part, Hole) for val in part.axes())


def _shape(parts: Sequence[Part]) -> tuple[str, ...]:
    return tuple(part.text if isinstance(part, Token) else f"<{type(part.values).__name__}>" for part in parts)


def _split_positions(parts: Sequence[Part]) -> tuple[tuple[Part, ...], ...]:
    positions: list[list[Part]] = [[]]
    for part in parts:
        if isinstance(part, Token) and part.text == _SEPARATOR.text:
            positions.append([])
        else:
            positions[-1].append(part)
    return tuple(tuple(group) for group in positions)


@dataclass(frozen=True)
class Box:
    """Cartesian product of accepted syntax values across a candidate encoding."""

    spellings: frozenset[str]
    shape: tuple[str, ...]
    values: tuple[Values, ...]

    @classmethod
    def of(cls, spellings: frozenset[str], parts: Sequence[Part]) -> Box:
        return cls(spellings, _shape(parts), _axes(parts))

    def line(self, spelling: str, values: Sequence[Values] | None = None) -> str:
        """Render one concrete source line from this `Box` or narrowed `values`."""
        samples = iter(values if values is not None else self.values)
        text, notes = "", []
        for item in self.shape:
            value = next(samples) if item.startswith("<") else None
            written = value.sample() if value is not None else item
            if item == _EXPRESSION_SHAPE:
                distance = next(samples)
                if distance != Integers.known():
                    notes.append(_at(written, distance))
            if item in _SPACED:
                text += f" {written} "
            elif item == _SEPARATOR.text:
                text += f"{written} "
            else:
                text += written
        rendered = f"{spelling} {text}" if text else spelling
        return rendered + (f" ; {'; '.join(notes)}" if notes else "")


def _at(written: str, distance: Values) -> str:
    if written.lstrip("-").isdigit() and distance.sample().lstrip("-").isdigit():
        return f"the instruction is at {int(written) - int(distance.sample())}"
    return f"{written} is {distance.sample()} from the instruction"


def meet(first: Sequence[Values], second: Sequence[Values]) -> tuple[Values, ...] | None:
    """Pointwise intersection across two value tuples; `None` if any position becomes empty."""
    found = tuple(left & right for left, right in zip(first, second, strict=True))
    return found if all(found) else None


def uncovered(piece: tuple[Values, ...], covers: Sequence[Sequence[Values]]) -> tuple[Values, ...] | None:
    """Return one uncovered sub-box of `piece`, or `None` if `covers` cover all of `piece`."""
    for index, cover in enumerate(covers):
        if meet(piece, cover) is None:
            continue
        for place, (values, taken) in enumerate(zip(piece, cover, strict=True)):
            outside = values - taken
            if outside:
                inside = values & taken
                left = uncovered((*piece[:place], inside, *piece[place + 1 :]), covers[index:])
                if left is not None:
                    return left
                return uncovered((*piece[:place], outside, *piece[place + 1 :]), covers[index + 1 :])
        return None
    return piece


@dataclass(frozen=True, eq=False)
class Way:
    """One syntactic realization of an operand group along with its chosen EA encodings."""

    way_id: int
    parts: tuple[Part, ...]
    eas: tuple[EaEncoding, ...]
    bytes: int = field(init=False)
    shape: tuple[str, ...] = field(init=False)
    positions: tuple[tuple[str, ...], ...] = field(init=False)
    values: tuple[Values, ...] = field(init=False)
    split_parts: tuple[tuple[Part, ...], ...] = field(init=False)

    def __post_init__(self) -> None:
        found = _shape(self.parts)
        positions: list[tuple[str, ...]] = [()]
        for item in found:
            if item == _SEPARATOR.text:
                positions.append(())
            else:
                positions[-1] += (item,)
        object.__setattr__(self, "bytes", sum(ea.bytes for ea in self.eas))
        object.__setattr__(self, "shape", found)
        object.__setattr__(self, "positions", tuple(positions))
        object.__setattr__(self, "values", _axes(self.parts))
        object.__setattr__(self, "split_parts", _split_positions(self.parts))

    @property
    def choices(self) -> tuple[str, ...]:
        return tuple(ea.describe() for ea in self.eas)


@dataclass(frozen=True, eq=False)
class Template:
    """One instruction form variant at a single operation size ready for source matching."""

    template_id: int
    instruction: Instruction
    form: int
    variant: Variant
    size: Size | None
    spellings: Mapping[str, Mapping[str, int]]
    base: int
    lengths: frozenset[int]
    requirements: tuple[PredicateField, ...]
    payloads: tuple[str, ...]
    groups: tuple[tuple[Way, ...], ...]

    @cached_property
    def required(self) -> frozenset[str]:
        return frozenset(str(needed.path) for needed in self.requirements)

    @property
    def extended(self) -> bool:
        return bool(self.lengths)

    @property
    def positions(self) -> int:
        return sum(len(group[0].positions) for group in self.groups if group)


@dataclass(frozen=True)
class Encoding:
    """One concrete selected `Template` + `Way` combination with bound source values."""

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
            parts += ([_SEPARATOR] if index else []) + list(way.parts)
        return Box.of(frozenset(self.template.spellings), parts)

    def describe(self) -> str:
        items = [f"{self.template.instruction.name} form {self.template.form} {self.template.variant.encoding.bits}"]
        items += [choice for way in self.ways for choice in way.choices] + list(self.template.payloads)
        needs = sorted(needed.identity for needed in self.template.requirements)
        return ", ".join(items) + f"; {self.length} bytes" + (f"; needs {' '.join(needs)}" if needs else "")


def _address_parts(
    ctx: SpellContext,
    found: Address,
    fields: Mapping[str, RegisterField],
    displacement: Integers | None,
    scale: Scale,
    owner: str,
) -> list[tuple[Part, ...]]:
    owners = (owner,)

    def reg_hole(letter: str) -> Hole:
        fld = fields[letter]
        return ctx.register_hole(fld.group.target, None, owners, into=ToEa(owner, letter))

    def reg_parts(reg: FieldRegister | FixedRegister) -> tuple[Part, ...]:
        hole = (
            reg_hole(reg.field.name)
            if isinstance(reg, FieldRegister)
            else ctx.fixed_register_hole(reg.target.target.name, owners)
        )
        if reg.update is Update.POST_INC:
            return (hole, Token("++"))
        if reg.update is Update.PRE_DEC:
            return (Token("--"), hole)
        return (hole,)

    head: list[Part] = [Token("[")]
    if found.segment_field is not None:
        head += [reg_hole(found.segment_field.name), Token(":")]
    head += list(reg_parts(found.base)) if found.base is not None else [Hole(Integers.point(0), owners)]
    if found.index is not None:
        head += [Token("+"), *reg_parts(found.index), Token("*"), ctx.scale_part(scale, owners)]
    if displacement is None:
        return [(*head, Token("]"))]
    out = [(*head, Token("+"), Hole(displacement, owners, into=ToEa(owner)), Token("]"))]
    if 0 in displacement:
        out.append((*head, Token("]")))
    return out


class _TemplateBuilder:
    """Stateful per-build `SpellContext` owning group/EA spelling caches without global state."""

    def __init__(self, isa: Isa, extensions: AssemblerExtension, sample_statement: str) -> None:
        self._isa = isa
        self._address_bits = isa.address_bits
        self._extensions = extensions
        self._sample_statement = sample_statement
        self._registers: dict[
            tuple[Path, frozenset[int] | None, int], tuple[Names, Mapping[str, frozenset[str]], Mapping[str, int]]
        ] = {}
        self._ea_ways: dict[tuple[object, ...], tuple[Spelled, ...]] = {}
        self._next_way_id = 0

    @property
    def address_bits(self) -> int:
        return self._address_bits

    def new_way(self, parts: tuple[Part, ...], eas: tuple[EaEncoding, ...]) -> Way:
        way_id = self._next_way_id
        self._next_way_id += 1
        return Way(way_id=way_id, parts=parts, eas=eas)

    def register_hole(
        self,
        group: RegisterGroup,
        allowed: frozenset[int] | None,
        owners: tuple[str, ...],
        per_value: int = 1,
        into: Destination = None,
    ) -> Hole:
        cache_key = (group.path, allowed, per_value)
        cached = self._registers.get(cache_key)
        if cached is None:
            members = [(m.name, m.encoding) for m in group.members if m.encoding is not None]
            registers: dict[str, frozenset[str]] = {}
            codes: dict[str, int] = {}
            for name, encoding in members:
                index = encoding // per_value
                if encoding % per_value or (allowed is not None and index not in allowed):
                    continue
                if per_value == 1:
                    registers[name] = frozenset({name})
                    codes[name] = index
                else:
                    selected = frozenset(other for other, code in members if encoding <= code < encoding + per_value)
                    pair_label = group.pair_name(index)
                    registers[pair_label] = selected
                    codes[pair_label] = index
            cached = (Names(frozenset(registers)), MappingProxyType(registers), MappingProxyType(codes))
            self._registers[cache_key] = cached
        names, registers_map, codes_map = cached
        return Hole(names, owners, registers_map, into=into, codes=codes_map)

    def fixed_register_hole(self, name: str, owners: tuple[str, ...]) -> Hole:
        return Hole(Names(frozenset({name})), owners, {name: frozenset({name})})

    def scale_part(self, scale: Scale, owners: tuple[str, ...]) -> Part:
        if isinstance(scale, ScaleGroup):
            return Token(scale.group.target.identity)
        return Hole(Integers.point(scale.bytes), owners, literal=True)

    def _integer_spelled(
        self,
        operand: Operand,
        writing: Writing,
        *,
        signed: bool,
        width: int | None,
        unknown: bool,
    ) -> list[Spelled]:
        values = field_integers(
            writing.bits[operand.name],
            signed,
            width,
            writing.allowed.get(operand.name),
            unknown,
        )
        return [Spelled((Hole(values, (operand.name,), into=ToOperand(operand.name)),))]

    def spell_operand(self, operand: Operand, writing: Writing) -> Sequence[Spelled]:
        for cls in type(operand).__mro__:
            if cls in self._extensions.operands:
                return self._extensions.operands[cls](operand, writing, self)
        if isinstance(operand, op_imm.ImmediateOperand):
            width = operand.resolve_value_bits(writing.operands, writing.size, writing.where)
            if isinstance(width, WidthRule):
                raise LoadError(f"{writing.where}: the implementation sets the width of the immediate {operand.name}")
            return self._integer_spelled(
                operand,
                writing,
                signed=operand.signed,
                width=width,
                unknown=operand.name in writing.payload,
            )
        if isinstance(operand, (op_cr.ControlRegisterOperand, op_cpuid.CpuidIndexOperand)):
            return self._integer_spelled(
                operand,
                writing,
                signed=False,
                width=None,
                unknown=operand.name in writing.payload,
            )
        if isinstance(operand, op_table.TableOperand):
            return self._integer_spelled(operand, writing, signed=False, width=None, unknown=False)
        if isinstance(operand, op_rel.RelativeTargetOperand):
            bits = writing.bits[operand.name]
            distance = field_integers(
                bits,
                True,
                self._address_bits,
                writing.allowed.get(operand.name),
                unknown=False,
            )
            target = (
                Integers(Integers.known().intervals, frozenset({Unknown(bits, relative=True)}))
                if operand.name in writing.payload
                else Integers.known()
            )
            return [Spelled((Hole(target, (operand.name,), distance=distance, into=ToOperand(operand.name)),))]
        if isinstance(operand, FixedImmediateOperand):
            return [Spelled((Hole(Integers.point(operand.value), (operand.name,)),))]
        if isinstance(operand, FixedRegisterOperand):
            return [Spelled((self.fixed_register_hole(operand.target.target.name, (operand.name,)),))]
        if isinstance(operand, op_reg.RegisterOperand):
            hole = self.register_hole(
                operand.group.target,
                writing.allowed.get(operand.name),
                (operand.name,),
                type(operand).SELECTOR_PER_VALUE,
                into=ToOperand(operand.name),
            )
            return [Spelled((hole,))]
        if isinstance(operand, op_next.NextInstructionOperand):
            return [Spelled((Hole(Statements(present=True, sample_text=self._sample_statement), (operand.name,)),))]
        if isinstance(operand, op_ea.EaOperand):
            width = operand.resolve_value_bits(writing.operands, writing.size, writing.where)
            scale = operand.resolve_scale(writing.operands, writing.size, writing.where)
            excluded = frozenset(form.target.path for form in operand.exclude)
            try:
                return self._ways_for_profile(operand.profile.target, excluded, EaWriting(operand.name, width, scale))
            except LoadError as error:
                raise LoadError(f"{writing.where}: {error}") from None
        raise LoadError(f"{writing.where}: a line of assembler source does not write {operand.name} ({operand.kind})")

    def _ways_for_profile(
        self,
        profile: Profile,
        excluded: frozenset[Path],
        writing: EaWriting,
    ) -> tuple[Spelled, ...]:
        scale_key: object = (
            ("bytes", writing.scale.bytes)
            if isinstance(writing.scale, ScaleBytes)
            else ("group", writing.scale.group.target.path)
        )
        width_key: object = ("rule", writing.width.name) if isinstance(writing.width, WidthRule) else writing.width
        cache_key = (profile.path, excluded, writing.owner, width_key, scale_key)
        cached = self._ea_ways.get(cache_key)
        if cached is not None:
            return cached

        forms = [form for form in profile.all_forms if form.path not in excluded]
        result: list[Spelled] = []
        for form in forms:
            if isinstance(form, ea_escape.EscapeForm):
                for encoding in form.encodings(self._address_bits):
                    length = form.descriptor_bytes(encoding.variant)
                    for ext in forms:
                        if isinstance(ext, ea_extended.ExtendedForm) and ext.descriptor_length() == length:
                            result.extend(self._spell_extended(ext, writing, form, encoding))
            elif not isinstance(form, ea_extended.ExtendedForm):
                result.extend(self._spell_ea_form(form, writing))
        out = tuple(result)
        self._ea_ways[cache_key] = out
        return out

    def _spell_extended(
        self,
        ext: ea_extended.ExtendedForm,
        writing: EaWriting,
        escape: ea_escape.EscapeForm,
        encoding: CompactEncoding[ea_escape.EscapeVariant, Any],
    ) -> list[Spelled]:
        disp = encoding.payload
        values = (
            None if disp is None else field_integers(disp.bits, disp.signed, self._address_bits, None, unknown=True)
        )
        writings = _address_parts(self, ext.address, ext.register_fields(), values, writing.scale, writing.owner)
        chosen = EaEncoding(writing.owner, EaChoice(escape, encoding, ext))
        return [Spelled(parts, chosen) for parts in writings]

    def _spell_ea_form(self, form: EaForm, writing: EaWriting) -> Sequence[Spelled]:
        for cls in type(form).__mro__:
            if cls in self._extensions.ea_forms:
                return self._extensions.ea_forms[cls](form, writing, self)
        owner = writing.owner
        if isinstance(form, ea_immediate.ImmediateForm):
            if not isinstance(writing.width, int):
                raise LoadError(f"{owner} has no fixed width for an immediate of {form.path}")
            found: list[Spelled] = []
            for encoding in form.encodings(self._address_bits):
                payload = encoding.payload
                assert payload is not None
                values = field_integers(payload.bits, payload.signed, writing.width, None, unknown=True)
                found.append(
                    Spelled((Hole(values, (owner,), into=ToEa(owner)),), EaEncoding(owner, EaChoice(form, encoding)))
                )
            return found
        if isinstance(form, ea_memory.MemoryForm):
            found = []
            for encoding in form.encodings(self._address_bits):
                payload = encoding.payload
                disp_values: Integers | None = (
                    None
                    if payload is None
                    else field_integers(payload.bits, payload.signed, self._address_bits, None, unknown=True)
                )
                if form.role is Role.ABSOLUTE:
                    assert disp_values is not None
                    writings: list[tuple[Part, ...]] = [
                        (Token("["), Hole(disp_values, (owner,), into=ToEa(owner)), Token("]"))
                    ]
                else:
                    writings = _address_parts(
                        self, form.address, form.register_fields(), disp_values, writing.scale, owner
                    )
                found.extend(Spelled(parts, EaEncoding(owner, EaChoice(form, encoding))) for parts in writings)
            return found
        raise LoadError(f"a line of assembler source does not write the EA form {form.path} alone")


def _sample_nested_statement(isa: Isa) -> str:
    for inst in isa.instructions():
        unit = isa.unit_of(inst)
        if unit is not None and unit.is_base:
            for form in inst.forms:
                if not form.syntax_order:
                    for _, spellings in form_spellings(inst.name, inst.aliases, form.operands_by_name, str(inst.path)):
                        if spellings:
                            return f"({min(spellings)})"
    return "()"


def _spans(listed: Sequence[Operand], form: InstructionForm) -> list[tuple[int, int]]:
    def position(name: str) -> int:
        for index, operand in enumerate(listed):
            if operand.name == name:
                return index
            parts = getattr(operand, "parts", ())
            if any(part.name == name for part in parts):
                return index
        raise ValueError(f"operand {name!r} not in syntax_order")

    spans = [(index, index) for index in range(len(listed))]
    relations: Sequence[OverlapRestriction | SumRestriction] = [*form.overlaps, *form.sums]
    for relation in relations:
        first, last = sorted(position(name) for name in relation.operands)
        merged = [span for span in spans if span[1] < first or span[0] > last]
        inside = [span for span in spans if span not in merged]
        merged.append((min(span[0] for span in inside), max(span[1] for span in inside)))
        spans = sorted(merged)
    return spans


def _apart(overlap: OverlapRestriction, line: tuple[Part, ...]) -> list[tuple[Part, ...]]:
    first, second = overlap.operands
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
    (left,) = [index for index, found in enumerate(line) if isinstance(found, Hole) and first in found.owners]
    (right,) = [index for index, found in enumerate(line) if isinstance(found, Hole) and second in found.owners]
    hole, other = line[left], line[right]
    assert isinstance(hole, Hole) and isinstance(hole.values, Integers)
    assert isinstance(other, Hole) and isinstance(other.values, Integers)
    for low, high in hole.values.intervals:
        assert low is not None and high is not None
        for value in range(low, high + 1):
            limit = size - value % (1 << bits) - 1
            kept = other.values & Integers.of([(0, limit)])
            if kept:
                narrowed = list(line)
                narrowed[left] = hole.taking(Integers.point(value))
                narrowed[right] = other.taking(kept)
                yield tuple(narrowed)


def _related(form: InstructionForm, writing: Writing, line: tuple[Part, ...]) -> list[tuple[Part, ...]]:
    owners = {owner for part in line if isinstance(part, Hole) for owner in part.owners}
    lines = [line]
    for overlap in form.overlaps:
        if set(overlap.operands) <= owners:
            lines = [narrowed for item in lines for narrowed in _apart(overlap, item)]
    for limit in form.sums:
        first, second = limit.operands
        if {first, second} <= owners:
            below_op = writing.operands[limit.below]
            below_bits = below_op.operand_width(writing.size)
            assert isinstance(below_bits, int), f"{writing.where}: an operand sum needs the integer bound"
            bits = writing.bits[first]
            lines = [narrowed for item in lines for narrowed in _below(first, second, below_bits, bits, item)]
    return lines


def build_templates(isa: Isa, extensions: AssemblerExtension | None = None) -> list[Template]:
    """Compile matching `Template` records across every instruction form in `isa`."""
    resolved_ext = extensions if extensions is not None else load_assembler_extensions(isa)
    builder = _TemplateBuilder(isa, resolved_ext, _sample_nested_statement(isa))
    opcode_space = isa.opcode_space()
    found: list[Template] = []
    next_template_id = 0

    for instruction in isa.instructions():
        unit = isa.unit_of(instruction)
        for index, form in enumerate(instruction.forms):
            where = f"{instruction.path} form {index}"
            space: Space = form.opcode_space.target
            lengths = opcode_space.lengths(space)
            requirements = form.all_required_cpuid(unit, instruction.required_cpuid)
            operands_by_name = form.operands_by_name
            listed = [operands_by_name[name] for name in form.syntax_order]
            spans = _spans(listed, form)
            for variant in form.variants:
                bits = form.widths(variant)
                allowed: dict[str, frozenset[int] | None] = {
                    op.name: op.allowed_encodings(variant.encoding.single_run(letter).width, where)
                    for letter, op in form.fields.items()
                }
                for p_name in form.payload:
                    allowed[p_name] = None
                payload_frozenset = frozenset(form.payload)
                trailing = tuple(f"<{op.payload_notation(variant.bits[name])}>" for name, op in form.payload.items())
                base_len = form.record(variant).base_length
                for size, spellings in form_spellings(instruction.name, instruction.aliases, operands_by_name, where):
                    writing = Writing(
                        bits=bits,
                        payload=payload_frozenset,
                        allowed=allowed,
                        size=size.bits if size is not None else None,
                        operands=operands_by_name,
                        where=where,
                    )
                    spelled_per_pos = [builder.spell_operand(op, writing) for op in listed]
                    groups: list[tuple[Way, ...]] = []
                    for start, end in spans:
                        group_ways: list[Way] = []
                        for chosen in product(*spelled_per_pos[start : end + 1]):
                            parts: list[Part] = []
                            for pos_idx, item in enumerate(chosen):
                                parts += ([_SEPARATOR] if pos_idx else []) + list(item.parts)
                            eas = tuple(item.ea for item in chosen if item.ea is not None)
                            for narrowed in _related(form, writing, tuple(parts)):
                                group_ways.append(builder.new_way(narrowed, eas))
                        groups.append(tuple(group_ways))
                    found.append(
                        Template(
                            template_id=next_template_id,
                            instruction=instruction,
                            form=index,
                            variant=variant,
                            size=size,
                            spellings={k.upper(): v for k, v in spellings.items()},
                            base=base_len,
                            lengths=lengths,
                            requirements=requirements,
                            payloads=trailing,
                            groups=tuple(groups),
                        )
                    )
                    next_template_id += 1
    return found


def _match_hole(
    hole: Hole,
    tokens: Sequence[SyntaxToken],
    registers: frozenset[str],
    address: int,
    widths: Mapping[str, int] | None,
) -> Bound | None:
    values = hole.values
    if isinstance(values, Names):
        if len(tokens) == 1 and isinstance(tokens[0], NameToken):
            upper = tokens[0].name.upper()
            if upper in values.names:
                return upper
        return None
    if isinstance(values, Integers):
        return eval_expression(
            tokens,
            registers,
            expected=values,
            distance=hole.distance,
            address=address,
            widths=widths,
            literal_only=hole.literal,
        )
    return None


def _match_parts(
    parts: Sequence[Part],
    tokens: Sequence[SyntaxToken],
    registers: frozenset[str],
    address: int,
    widths: Mapping[str, int] | None,
) -> tuple[Bound, ...] | None:
    if not parts:
        return () if not tokens else None
    part, rest = parts[0], parts[1:]
    if isinstance(part, Token):
        if not tokens:
            return None
        tok = tokens[0]
        matches = (isinstance(tok, PunctToken) and tok.text == part.text) or (
            isinstance(tok, NameToken) and tok.name.upper() == part.text.upper()
        )
        if not matches:
            return None
        return _match_parts(rest, tokens[1:], registers, address, widths)

    if isinstance(part.values, Integers):
        max_end = 1 if part.literal else len(tokens)
        for end in range(1, max_end + 1):
            val = _match_hole(part, tokens[:end], registers, address, widths)
            if val is not None:
                tail = _match_parts(rest, tokens[end:], registers, address, widths)
                if tail is not None:
                    return (val, *tail)
        return None

    if not tokens:
        return None
    taken = _match_hole(part, tokens[:1], registers, address, widths)
    if taken is None:
        return None
    tail = _match_parts(rest, tokens[1:], registers, address, widths)
    return None if tail is None else (taken, *tail)


def _match_operand(
    parts: Sequence[Part],
    operand: OperandSyntax,
    registers: frozenset[str],
    address: int,
    widths: Mapping[str, int] | None,
) -> tuple[Bound, ...] | None:
    if isinstance(operand, NestedStatement):
        if len(parts) == 1 and isinstance(parts[0], Hole) and isinstance(parts[0].values, Statements):
            return (Body(operand.statement),) if parts[0].values.present else None
        return None
    if isinstance(operand, FloatLiteral):
        if len(parts) == 1 and isinstance(parts[0], Hole) and isinstance(parts[0].values, TokenValues):
            encoded = parts[0].values.read(operand.text)
            return (encoded,) if encoded is not None else None
        return None
    if isinstance(operand, ExpressionSyntax):
        return _match_parts(parts, operand.tokens, registers, address, widths)
    if isinstance(operand, AddressSyntax):
        return _match_parts(parts, operand.tokens, registers, address, widths)
    return None


def _match_way(
    way: Way,
    operands: Sequence[OperandSyntax],
    registers: frozenset[str],
    address: int,
    widths: Mapping[str, int] | None,
) -> tuple[Bound, ...] | None:
    bound: list[Bound] = []
    for pos_parts, operand in zip(way.split_parts, operands, strict=True):
        matched = _match_operand(pos_parts, operand, registers, address, widths)
        if matched is None:
            return None
        bound.extend(matched)
    return tuple(bound)


def taking(
    found: Sequence[Template],
    statement: Statement,
    registers: frozenset[str],
    address: int,
    widths: Mapping[str, int] | None = None,
) -> list[Encoding]:
    """Return every `Encoding` in `found` matching `statement`, sorted shortest-first (U-279..U-281)."""
    requested = statement.requested
    if requested is not None and not any(requested in template.lengths for template in found):
        raise ValueError(f"LEN {requested}: no length field gives a length of {requested} bytes")
    encodings: list[Encoding] = []
    num_operands = len(statement.operands)
    for template in found:
        if statement.spelling not in template.spellings or num_operands != template.positions:
            continue
        if requested is not None and requested not in template.lengths:
            continue
        start = 0
        chosen: list[list[tuple[Way, tuple[Bound, ...]]]] = []
        possible = True
        for group in template.groups:
            width = len(group[0].positions)
            slice_ops = statement.operands[start : start + width]
            matches = [
                (way, bound)
                for way in group
                if (bound := _match_way(way, slice_ops, registers, address, widths)) is not None
            ]
            if not matches:
                possible = False
                break
            chosen.append(matches)
            start += width
        if not possible:
            continue
        for picked in product(*chosen):
            encodings.append(
                Encoding(
                    template,
                    tuple(way for way, _ in picked),
                    tuple(bound for _, bound in picked),
                )
            )
    if requested is not None:
        encodings = [enc for enc in encodings if enc.length <= requested]
    return sorted(encodings, key=lambda enc: enc.length)


type Shape = tuple[tuple[str, ...], ...]


@dataclass(frozen=True)
class Tie:
    """Source line, its shortest byte length, and the tied shortest encodings."""

    line: str
    length: int
    encodings: tuple[Encoding, ...]
    requested: bool

    def describe(self) -> str:
        header = with_length(self.length, self.line) if self.requested else self.line
        return "\n".join([f"{header}  ({self.length} bytes)", *(f"  {enc.describe()}" for enc in self.encodings)])


def find_ties(found: Sequence[Template], widths: frozenset[int] | None = None) -> list[Tie]:
    """Find every source line accepted by two or more shortest encodings (with and without `LEN`)."""
    if widths is not None:
        found = [_restrict_symbols(template, widths) for template in found]
    return _ties(found, False) + _ties([t for t in found if t.extended], True)


def _restrict_symbols(template: Template, widths: frozenset[int]) -> Template:
    def narrow_part(part: Part) -> Part:
        if isinstance(part, Hole) and isinstance(part.values, Integers):
            return part.taking(part.values.symbols(widths))
        return part

    groups = tuple(
        tuple(Way(way.way_id, tuple(narrow_part(part) for part in way.parts), way.eas) for way in group)
        for group in template.groups
    )
    return replace(template, groups=groups)


def _ties(found: Sequence[Template], requested: bool) -> list[Tie]:
    by_spelling: dict[str, list[Template]] = defaultdict(list)
    for template in found:
        for spelling in template.spellings:
            by_spelling[spelling].append(template)
    reported: dict[object, Tie] = {}
    for spelling in sorted(by_spelling):
        members = by_spelling[spelling]
        shared = _shared(members)
        for full, sharing in shared.items():
            for key, tie in _joint(spelling, full, sharing, requested):
                reported.setdefault(key, tie)
        for template in members:
            for key, tie in _alone(spelling, template, shared, requested):
                reported.setdefault(key, tie)
    return list(reported.values())


def _group_width(group: set[tuple[tuple[str, ...], ...]] | Sequence[Way]) -> int:
    if isinstance(group, set):
        return len(next(iter(group)))
    return len(group[0].positions)


def _writes(shapes: list[set[tuple[tuple[str, ...], ...]]], full: Shape) -> bool:
    start = 0
    for group in shapes:
        width = _group_width(group)
        if full[start : start + width] not in group:
            return False
        start += width
    return True


def _shared(members: Sequence[Template]) -> dict[Shape, list[Template]]:
    shared: dict[Shape, list[Template]] = defaultdict(list)
    shapes = [[{way.positions for way in group} for group in t.groups] for t in members]
    by_position = [
        [{pos_shape[offset] for pos_shape in grp} for grp in item for offset in range(_group_width(grp))]
        for item in shapes
    ]
    for first in range(len(members)):
        for second in range(first + 1, len(members)):
            if members[first].positions != members[second].positions:
                continue
            common = [left & right for left, right in zip(by_position[first], by_position[second], strict=True)]
            if not all(common):
                continue
            for full in product(*common):
                if _writes(shapes[first], full) and _writes(shapes[second], full):
                    for index in (first, second):
                        if members[index] not in shared[full]:
                            shared[full].append(members[index])
    return shared


def _spans_of(template: Template) -> list[tuple[int, int]]:
    spans, start = [], 0
    for group in template.groups:
        width = _group_width(group)
        spans.append((start, width))
        start += width
    return spans


def _slices(template: Template, full: Shape) -> list[list[Way]]:
    start, found = 0, []
    for group in template.groups:
        width = _group_width(group)
        found.append([way for way in group if way.positions == full[start : start + width]])
        start += width
    return found


def _same_ways(ways: Sequence[Way]) -> tuple[object, ...]:
    return tuple((way.positions, way.values, way.bytes) for way in ways)


def _joint(spelling: str, full: Shape, sharing: Sequence[Template], requested: bool) -> Iterator[tuple[object, Tie]]:
    slices = [_slices(t, full) for t in sharing]
    spans = [_spans_of(t) for t in sharing]
    common: dict[tuple[int, int], Sequence[Way]] = {}
    for span, ways in zip(spans[0], slices[0], strict=True):
        found_in = [item[spans[idx].index(span)] if span in spans[idx] else None for idx, item in enumerate(slices)]
        if all(other is not None and _same_ways(other) == _same_ways(ways) for other in found_in):
            common[span] = ways
    fill = {span: min(ways, key=lambda way: way.bytes) for span, ways in common.items()}
    found = sorted(
        (
            Encoding(t, ways)
            for t, item, own in zip(sharing, slices, spans, strict=True)
            for ways in product(
                *([fill[span]] if span in fill else group for span, group in zip(own, item, strict=True))
            )
        ),
        key=lambda enc: enc.length,
    )
    covers: dict[tuple[int, frozenset[str]], list[tuple[Values, ...]]] = {}
    for first, left in enumerate(found):
        for right in found[first + 1 :]:
            if right.length != left.length:
                break
            piece = meet(left.values, right.values)
            if piece is None:
                continue
            allowed = left.template.required | right.template.required
            shorter = covers.setdefault(
                (left.length, allowed),
                [item.values for item in found if item.length < left.length and item.template.required <= allowed],
            )
            rest = uncovered(piece, shorter)
            if rest is None:
                continue
            point = tuple(values.single() for values in rest)
            tied = tuple(
                item
                for item in found
                if item.length == left.length
                and item.template.required <= allowed
                and meet(item.values, point) is not None
            )
            key = (requested, frozenset((item.template.template_id, *(w.way_id for w in item.ways)) for item in tied))
            yield key, Tie(left.box().line(spelling, point), left.length, tied, requested)
    if found:
        shortest = found[0]
        own = _spans_of(shortest.template)
        for span, common_ways in common.items():
            yield from _group_ties(spelling, shortest.template, own.index(span), common_ways, shortest.ways, requested)


def _completion(
    template: Template, index: int, way: Way, shared: dict[Shape, list[Template]]
) -> tuple[Way, ...] | None:
    choices: list[list[Way]] = []
    for position, group in enumerate(template.groups):
        if position != index:
            shortest: dict[tuple[tuple[str, ...], ...], Way] = {}
            for other in sorted(group, key=lambda item: -item.bytes):
                shortest[other.positions] = other
            choices.append(list(shortest.values()))
    for others in product(*choices):
        ordered = (*others[:index], way, *others[index:])
        if tuple(pos for item in ordered for pos in item.positions) not in shared:
            return tuple(others)
    return None


def _alone(
    spelling: str, template: Template, shared: dict[Shape, list[Template]], requested: bool
) -> Iterator[tuple[object, Tie]]:
    for index, group in enumerate(template.groups):
        by_shape: dict[tuple[str, ...], list[Way]] = defaultdict(list)
        for way in group:
            by_shape[way.shape].append(way)
        for ways in by_shape.values():
            others = _completion(template, index, ways[0], shared)
            if others is not None:
                yield from _group_ties(
                    spelling, template, index, ways, (*others[:index], ways[0], *others[index:]), requested
                )


def _group_ties(
    spelling: str,
    template: Template,
    index: int,
    ways: Sequence[Way],
    filled: Sequence[Way],
    requested: bool,
) -> Iterator[tuple[object, Tie]]:
    ordered = sorted(ways, key=lambda way: way.bytes)
    for first, left in enumerate(ordered):
        for right in ordered[first + 1 :]:
            if right.bytes != left.bytes:
                break
            piece = meet(left.values, right.values)
            if piece is None:
                continue
            rest = uncovered(piece, [way.values for way in ordered if way.bytes < left.bytes])
            if rest is None:
                continue
            point = tuple(values.single() for values in rest)
            tied = [way for way in ordered if way.bytes == left.bytes and meet(way.values, point) is not None]
            encodings = tuple(Encoding(template, (*filled[:index], way, *filled[index + 1 :])) for way in tied)
            values = [value for way in encodings[0].ways for value in way.values]
            offset = sum(len(way.values) for way in filled[:index])
            values[offset : offset + len(point)] = point
            key = (requested, template.template_id, index, frozenset(w.way_id for w in tied))
            yield key, Tie(encodings[0].box().line(spelling, values), encodings[0].length, encodings, requested)
