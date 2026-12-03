"""Instruction records: one per form, variant and value of each operand that splits the form (design D3)."""

from __future__ import annotations

import itertools
from collections.abc import Iterator
from dataclasses import dataclass

from bedrock.errors import LoadError
from bedrock.instruction import Instruction
from bedrock.instruction.form import Form, FormVariant
from bedrock.instruction.operand import Operand
from bedrock.instruction.operand.ea import EaOperand
from bedrock.instruction.operand.group import GroupOperand
from bedrock.instruction.operand.place import Place
from bedrock.instruction.syntax import SyntaxPlace
from bedrock.tablegen.feature import Features
from bedrock.tablegen.operand import Choice, Context, Definitions, Renderers
from bedrock.tablegen.td import Record, bits, dag, field_name, identifier, string

# The bit of the header that the code emitter fills: the length field of an extended framing.
UNSET = "?"
# The MCInst operands of an EA operand (BedrockEAOperand in the target's BedrockClasses.td).
EA_SUB_OPERANDS = 6


@dataclass(frozen=True)
class _Bit:
    """One header bit: a constant, unset, or bit number of an operand's field."""

    constant: str | None = None
    operand: str | None = None
    number: int = 0


def _header(
    form: Form, variant: FormVariant, choices: dict[str, Choice], operands: dict[str, Operand], where: str
) -> list[_Bit]:
    """The header bits from its first bit: the framing, then the variant's encoding."""
    space = form.opcode_space.get()
    header = [_Bit(constant=bit if bit in "01" else UNSET) for bit in space.framing.text]
    encoding = variant.encoding.text
    seen: dict[str, int] = {}
    for letter in encoding:
        if letter in "01":
            header.append(_Bit(constant=letter))
            continue
        operand = form.fields.label(letter)
        if operand is None:
            raise LoadError(f"{where}: encoding letter {letter} names no field")
        width = variant.encoding.run(letter).width
        index = seen.get(letter, 0)
        seen[letter] = index + 1
        number = width - 1 - index
        choice = choices.get(operand.name)
        if choice is not None:
            header.append(_Bit(constant=str((choice.value >> number) & 1)))
        else:
            header.append(_Bit(operand=operand.name, number=number))
            operands[operand.name] = operand
    return header


def _lets(header: list[_Bit], widths: dict[str, int]) -> list[str]:
    """let lines that give the header bits, one for each run of constants or of consecutive bits of one operand."""
    total = len(header)
    lines: list[str] = []
    start = 0
    while start < total:
        bit = header[start]
        end = start + 1
        if bit.operand is None:
            while (
                end < total
                and header[end].operand is None
                and (header[end].constant == UNSET) == (bit.constant == UNSET)
            ):
                end += 1
        else:
            while (
                end < total and header[end].operand == bit.operand and header[end].number == header[end - 1].number - 1
            ):
                end += 1
        high, low = total - 1 - start, total - end
        if bit.operand is not None:
            top, bottom = header[start].number, header[end - 1].number
            whole = top == widths[bit.operand] - 1 and bottom == 0
            source = field_name(bit.operand) if whole else f"{field_name(bit.operand)}{{{top}-{bottom}}}"
            lines.append(f"let Inst{{{high}-{low}}} = {source};")
        elif bit.constant != UNSET:
            run = "".join(header[i].constant or "" for i in range(start, end))
            lines.append(f"let Inst{{{high}-{low}}} = {bits(int(run, 2), len(run))};")
        start = end
    return lines


class Instructions:
    def __init__(self, renderers: Renderers, definitions: Definitions, features: Features, length_field: str) -> None:
        self.renderers = renderers
        self.definitions = definitions
        self.features = features
        # The letter of the length field in an extended framing.
        self.length_field = length_field
        # The header lengths in bits of the records written so far.
        self.widths: set[int] = set()
        # Each other spelling of a mnemonic, to the mnemonic of the records.
        self.aliases: dict[str, str] = {}
        # A BedrockOperandRelation row for each overlap and sum of each record.
        self.relations: list[Record] = []

    def records(self, instruction: Instruction) -> Iterator[Record]:
        for form_index, form in enumerate(instruction.forms):
            for variant_index, variant in enumerate(form.variants):
                yield from self._variant(instruction, form, form_index, variant, variant_index)

    def _variant(
        self, instruction: Instruction, form: Form, form_index: int, variant: FormVariant, variant_index: int
    ) -> Iterator[Record]:
        where = f"{instruction.path} form {form_index} variant {variant_index}"
        splitting: list[tuple[Operand, list[Choice]]] = []
        for operand in form.operands():
            choices = self.renderers.of(operand, where).choices(operand, where)
            if choices is not None:
                splitting.append((operand, choices))
        for combination in itertools.product(*(choices for _, choices in splitting)):
            choices = {operand.name: choice for (operand, _), choice in zip(splitting, combination, strict=True)}
            yield self._record(instruction, form, form_index, variant, variant_index, choices, splitting, where)

    def _record(
        self,
        instruction: Instruction,
        form: Form,
        form_index: int,
        variant: FormVariant,
        variant_index: int,
        choices: dict[str, Choice],
        splitting: list[tuple[Operand, list[Choice]]],
        where: str,
    ) -> Record:
        mnemonic = self._mnemonic(instruction.name, splitting, choices, where)
        self._aliases(instruction, form, splitting, choices, mnemonic, where)
        context = Context(instruction, form, variant, choices, self.definitions, where)
        header_operands: dict[str, Operand] = {}
        header = _header(form, variant, choices, header_operands, where)
        operands: list[tuple[str, Operand]] = []
        written: list[str] = []
        for name in form.syntax_order:
            operand = name.get()
            if operand.name in choices:
                raise LoadError(f"{where}: {operand.name} splits the form and is also in the operand list")
            text, parts = self.renderers.of(operand, where).written(operand, context, self.renderers)
            written.append(text)
            operands += parts
        listed = {operand.name for _, operand in operands} | {name.get().name for name in form.syntax_order}
        for operand in form.operands():
            if operand.name not in choices and operand.name not in listed:
                raise LoadError(f"{where}: the TableGen generator has no place for {operand.name}, which is not listed")
        widths = {found.name: variant.encoding.run(letter).width for letter, found in form.fields.labelled()}
        body = [
            f"bits<{widths[operand.name] if context.place(operand) is Place.FIELD else 0}> {field_name(operand.name)};"
            for _, operand in operands
        ]
        body += _lets(header, widths)
        signed = {operand.name for operand in form.payload if self.renderers.of(operand, where).signed_payload(operand)}
        body += _payload_order(form, variant, [operand for _, operand in operands], signed, where)
        if self.length_field in form.opcode_space.get().framing.text:
            body.append("let HasLength = 1;")
        repeat = instruction.repeat
        if repeat is not None and repeat.rep:
            body.append("let RepEligible = 1;")
        if repeat is not None and repeat.repcc_observes is not None:
            body.append("let RepccEligible = 1;")
        for _, operand in operands:
            body += self.renderers.of(operand, where).record_lines(operand, context)
        predicates = [self.features.predicate(field) for field in form.requirements]
        if predicates:
            body.append(f"let Predicates = [{', '.join(predicates)}];")
        text = mnemonic + (" " + ", ".join(written) if written else "")
        name = "_".join(
            [identifier(instruction.identity), str(form_index), str(variant_index)]
            + [identifier(choice.name) for choice in choices.values()]
        )
        ins = dag("ins", [f"{kind}:${field_name(operand.name)}" for kind, operand in operands])
        self.relations += _relations(name, form, [operand for _, operand in operands], choices, where)
        self.widths.add(len(header))
        return Record(name, [f"{header_class(len(header))}<(outs), {ins}, {string(text)}>"], body)

    def _mnemonic(
        self, head: str, splitting: list[tuple[Operand, list[Choice]]], choices: dict[str, Choice], where: str
    ) -> str:
        """head with the choice of each splitting operand written in; an operand without a choice is left out. A /name
        suffix follows the other suffixes (Assembler Syntax section).
        """
        ordered = sorted(splitting, key=lambda pair: pair[0].syntax_place is SyntaxPlace.ORDER)
        for operand, _ in ordered:
            if operand.name in choices:
                head = self.renderers.of(operand, where).mnemonic(operand, head, choices[operand.name])
        return head

    def _aliases(
        self,
        instruction: Instruction,
        form: Form,
        splitting: list[tuple[Operand, list[Choice]]],
        choices: dict[str, Choice],
        mnemonic: str,
        where: str,
    ) -> None:
        """The other spellings of the record's mnemonic: each other name of a chosen table row (JZ for JEQ), and each
        alias of the instruction that fixes the mnemonic operand to the record's choice (REP for REPT).
        """
        for operand, _ in splitting:
            choice = choices[operand.name]
            for alias in choice.aliases:
                spelled = {**choices, operand.name: Choice(choice.value, alias, choice.size)}
                self.aliases[self._mnemonic(instruction.name, splitting, spelled, where)] = mnemonic
        fixed = form.mnemonic_operand(where)
        for alias in instruction.aliases:
            if fixed is not None and choices[fixed.name].name == alias.value:
                rest = {name: choice for name, choice in choices.items() if name != fixed.name}
                self.aliases[self._mnemonic(alias.name, splitting, rest, where)] = mnemonic

    def relation_records(self) -> list[Record]:
        return self.relations

    def alias_records(self) -> list[Record]:
        return [
            Record("", [f"MnemonicAlias<{string(spelling)}, {string(target)}>"])
            for spelling, target in sorted(self.aliases.items())
        ]


# The TSFlags slots of the payload order: four EA operands and four other payloads; NONE marks an empty slot.
SLOTS = 4
NONE = 31


def _indices(listed: list[Operand]) -> tuple[dict[str, int], int]:
    """The MCInst operand index of each operand of a record, and the number of MCInst operands: an EA operand has
    EA_SUB_OPERANDS of them.
    """
    index: dict[str, int] = {}
    position = 0
    for operand in listed:
        index[operand.name] = position
        position += EA_SUB_OPERANDS if isinstance(operand, EaOperand) else 1
    return index, position


def _registers(form: Form, operand: Operand) -> list[GroupOperand]:
    """The register fields that an operand names: its own, or those of its parts (an address)."""
    if operand.parts:
        return [found for part in operand.parts for found in _registers(form, part.get())]
    if isinstance(operand, GroupOperand) and any(found is operand for found in form.fields):
        return [operand]
    return []


def _relations(name: str, form: Form, listed: list[Operand], choices: dict[str, Choice], where: str) -> list[Record]:
    """A BedrockOperandRelation row for each pair of register fields of one group that an overlap of the form pairs
    (Restrictions, Operand overlap), and one for each sum, whose limit is the bits of the record's operation size
    (Restrictions, Operand sum).
    """
    index, _ = _indices(listed)
    rows: list[str] = []
    for overlap in form.overlaps:
        first, second = (part.get() for part in overlap.operands)
        pairs = [
            (a, b) for a in _registers(form, first) for b in _registers(form, second) if a.group.get() is b.group.get()
        ]
        if not pairs:
            raise LoadError(f"{where}: an overlap of {first.name} and {second.name} needs register fields of one group")
        rows += [f"{name}, 0, {index[a.name]}, {index[b.name]}, 0" for a, b in pairs]
    for limit in form.sums:
        first, second = (part.get() for part in limit.operands)
        size = choices[limit.below.get().name].size
        if size is None:
            raise LoadError(f"{where}: the sum of {first.name} and {second.name} has no operation size")
        rows.append(f"{name}, 1, {index[first.name]}, {index[second.name]}, {size.bytes * 8}")
    return [Record("", [f"BedrockOperandRelation<{row}>"]) for row in rows]


def _payload_order(form: Form, variant: FormVariant, listed: list[Operand], signed: set[str], where: str) -> list[str]:
    """let lines for EAOperands and Payloads: the MCInst operand index of each EA operand and of each other payload,
    in the order that the form declares them (manual, Encoding chapter, Payload Order).
    """
    index, position = _indices(listed)
    eas = [index[operand.name] for operand in form.fields if isinstance(operand, EaOperand)]
    payloads = [
        index[operand.name]
        | ((variant.bits[operand.name] // 8).bit_length() - 1) << 5
        | (1 if operand.name in signed else 0) << 7
        for operand in form.payload
    ]
    if len(eas) > SLOTS or len(payloads) > SLOTS or position > NONE:
        raise LoadError(f"{where}: the payload order of the form does not fit the TSFlags slots")
    ea_value = sum((eas[slot] if slot < len(eas) else NONE) << (5 * slot) for slot in range(SLOTS))
    payload_value = sum((payloads[slot] if slot < len(payloads) else NONE) << (8 * slot) for slot in range(SLOTS))
    return [f"let EAOperands = {ea_value};", f"let Payloads = {payload_value};"]


def header_class(bits: int) -> str:
    return f"BedrockInst{bits}"


def decoder_tables(widths: set[int]) -> list[Record]:
    """For each header length that some record has, the decoder table that TableGen writes for it."""
    return [
        Record("", [f"BedrockDecoderTable<{width // 8}, [{{DecoderTableBedrock{width}}}]>"]) for width in sorted(widths)
    ]


def header_classes(widths: set[int]) -> str:
    """The instruction class of each opcode header length; bits<n> takes only a literal n."""
    return "".join(
        f"\nclass {header_class(width)}<dag outs, dag ins, string asm> : BedrockInst<outs, ins, asm> {{\n"
        f"  let Size = {width // 8};\n  field bits<{width}> Inst;\n  field bits<{width}> SoftFail = 0;\n}}\n"
        for width in sorted(widths)
    )
