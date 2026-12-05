"""Instruction assembler encoding assembler-source lines into bytes and relocation payloads (D9)."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from types import MappingProxyType

from bedrock.assembler.expression import SymbolExpr
from bedrock.assembler.extension import AssemblerExtension, EaEncoding, Hole, ToOperand
from bedrock.assembler.selection import Body, Bound, Encoding, Template, build_templates, taking
from bedrock.assembler.statement import Statement, SymbolToken, read_statement
from bedrock.register import Register
from bedrock.specification import Isa

NO_WIDTHS: Mapping[str, int] = MappingProxyType({})

type Value = int | SymbolExpr


@dataclass(frozen=True)
class PayloadField:
    """Relocation payload site recorded during assembly (`name`, byte `offset`, `bits`)."""

    name: str
    offset: int
    bits: int


@dataclass(frozen=True)
class Encoded:
    """Encoded instruction bytes and relocation payload sites for one source line."""

    data: bytes
    payloads: tuple[PayloadField, ...]


class Assembler:
    """Encodes lines of assembler source using the declarations in an `Isa`."""

    def __init__(self, isa: Isa, extensions: AssemblerExtension | None = None) -> None:
        self.templates: list[Template] = build_templates(isa, extensions)
        self.registers: frozenset[str] = frozenset(
            entity.name.upper() for entity in isa.entities.values() if isinstance(entity, Register)
        )
        self.opcode_space = isa.opcode_space()

    def _collect_symbol_tokens(self, line: str, address: int) -> list[SymbolToken]:
        statement = read_statement(line)
        found = taking(self.templates, statement, self.registers, address)
        return [
            term
            for encoding in found
            for values in encoding.bound
            for value in values
            if isinstance(value, SymbolExpr)
            for term in value.terms
        ]

    def symbols(self, line: str, address: int = 0) -> frozenset[str]:
        """Raw symbol references (e.g., ``target`` or ``` `R1`@abs64 ```) accepted by encodings of `line`."""
        return frozenset(term.raw for term in self._collect_symbol_tokens(line, address))

    def symbol_refs(self, line: str, address: int = 0) -> frozenset[SymbolToken]:
        """Structured `SymbolToken` entries accepted by encodings of `line`."""
        return frozenset(self._collect_symbol_tokens(line, address))

    def assemble(self, line: str, widths: Mapping[str, int] = NO_WIDTHS, address: int = 0) -> Encoded:
        """Assemble `line` at `address` using `widths` (in bits) for unresolved symbol payloads."""
        statement = read_statement(line)
        return self._assemble_statement(statement, line, widths, address)

    def _assemble_statement(
        self,
        statement: Statement,
        display_line: str,
        widths: Mapping[str, int],
        address: int,
    ) -> Encoded:
        found = taking(self.templates, statement, self.registers, address, widths)
        if not found:
            missing = sorted(
                {
                    term.raw
                    for encoding in taking(self.templates, statement, self.registers, address)
                    for values in encoding.bound
                    for value in values
                    if isinstance(value, SymbolExpr)
                    for term in value.terms
                }
                - set(widths)
            )
            if missing:
                raise ValueError(f"{display_line!r}: no payload width for {', '.join(missing)}")
            raise ValueError(f"{display_line!r}: no encoding takes it")
        shortest = [enc for enc in found if enc.length == found[0].length]
        if len(shortest) > 1:
            listed = "; ".join(enc.describe() for enc in shortest)
            raise ValueError(f"{display_line!r}: {len(shortest)} encodings are the shortest: {listed}")
        values = _Values.of(shortest[0], statement.spelling, address)
        data, payloads = self._bytes(shortest[0], values, statement.requested)
        for body in values.bodies:
            following = self._assemble_statement(body, display_line, widths, address + len(data))
            payloads += [PayloadField(item.name, item.offset + len(data), item.bits) for item in following.payloads]
            data += following.data
        return Encoded(data, tuple(payloads))

    def _bytes(self, encoding: Encoding, values: _Values, requested: int | None) -> tuple[bytes, list[PayloadField]]:
        template = encoding.template
        form = template.instruction.forms[template.form]
        record = form.record(template.variant)
        choices = {owner: ea.choice for owner, ea in values.eas.items()}
        layout = record.layout(choices)
        assert layout.length == encoding.length, f"{encoding.describe()}: a record of {layout.length} bytes"
        length = requested if requested is not None else layout.length
        named: list[PayloadField] = []
        payloads: dict[str, int] = {}
        for part in layout.parts:
            if part.descriptor:
                continue
            value = values.payloads.get(part.operand, 0)
            if isinstance(value, SymbolExpr):
                assert part.name is not None, f"{part.operand}: a payload has a notation"
                named.append(PayloadField(part.name, part.site.byte_offset(), part.site.bits))
                value = 0
            payloads[part.operand] = value
        fields = dict(values.fields)
        descriptors: dict[str, int] = {}
        for found in record.eas:
            choice = choices[found.operand.name]
            inside = values.ea_fields.get(found.operand.name, {})
            fields[found.letter] = choice.compact_value(inside)
            descriptor = choice.descriptor_value(inside)
            if descriptor is not None:
                descriptors[found.operand.name] = descriptor
        framing = self.opcode_space.framing(record.space, length)
        return record.encode(framing, fields, layout, descriptors, payloads, length), named


@dataclass
class _Values:
    letters: Mapping[str, str]
    fields: dict[str, int] = field(default_factory=dict)
    payloads: dict[str, Value] = field(default_factory=dict)
    eas: dict[str, EaEncoding] = field(default_factory=dict)
    ea_fields: dict[str, dict[str, int]] = field(default_factory=dict)
    bodies: list[Statement] = field(default_factory=list)

    @classmethod
    def of(cls, encoding: Encoding, spelling: str, address: int) -> _Values:
        template = encoding.template
        form = template.instruction.forms[template.form]
        found = cls({op.name: letter for letter, op in form.fields.items()})
        for name, value in template.spellings[spelling].items():
            found.operand(name, value)
        for way, bound in zip(encoding.ways, encoding.bound, strict=True):
            found.eas.update({ea.owner: ea for ea in way.eas})
            holes = [part for part in way.parts if isinstance(part, Hole)]
            for hole, bound_val in zip(holes, bound, strict=True):
                found.place(hole, bound_val, address)
        return found

    def operand(self, name: str, value: Value) -> None:
        if name in self.letters:
            assert isinstance(value, int), f"{name}: a field holds an integer"
            self.fields[self.letters[name]] = value
        else:
            self.payloads[name] = value

    def place(self, hole: Hole, bound: Bound, address: int) -> None:
        if isinstance(bound, Body):
            self.bodies.append(bound.statement)
            return
        into = hole.into
        if into is None:
            return
        value: Value = hole.codes[bound] if isinstance(bound, str) else bound
        if isinstance(value, int) and hole.distance is not None:
            value -= address
        if isinstance(into, ToOperand):
            self.operand(into.name, value)
        elif into.letter is None:
            self.payloads[into.owner] = value
        else:
            assert isinstance(value, int), f"{into.owner}: an EA field holds an integer"
            self.ea_fields.setdefault(into.owner, {})[into.letter] = value
