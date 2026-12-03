"""Instruction records: one per form, variant and value of each operand that splits the form (design D3)."""

from __future__ import annotations

import itertools
from collections.abc import Iterator
from dataclasses import dataclass

from bedrock.errors import LoadError
from bedrock.instruction import Instruction
from bedrock.instruction.form import Form, FormVariant
from bedrock.instruction.operand import Operand
from bedrock.instruction.operand.place import Place
from bedrock.tablegen.feature import Features
from bedrock.tablegen.operand import Choice, Context, Definitions, Renderers
from bedrock.tablegen.td import Record, bits, dag, identifier, string

# The bit of the header that the code emitter fills: the length field of an extended framing.
UNSET = "?"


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
            source = bit.operand if whole else f"{bit.operand}{{{top}-{bottom}}}"
            lines.append(f"let Inst{{{high}-{low}}} = {source};")
        elif bit.constant != UNSET:
            run = "".join(header[i].constant or "" for i in range(start, end))
            lines.append(f"let Inst{{{high}-{low}}} = {bits(int(run, 2), len(run))};")
        start = end
    return lines


class Instructions:
    def __init__(self, renderers: Renderers, definitions: Definitions, features: Features) -> None:
        self.renderers = renderers
        self.definitions = definitions
        self.features = features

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
        mnemonic = instruction.name
        for operand, _ in splitting:
            mnemonic = self.renderers.of(operand, where).mnemonic(operand, mnemonic, choices[operand.name])
        context = Context(instruction, form, variant, choices, self.definitions, where)
        header_operands: dict[str, Operand] = {}
        header = _header(form, variant, choices, header_operands, where)
        operands: list[tuple[str, Operand]] = []
        for name in form.syntax_order:
            operand = name.get()
            if operand.name in choices:
                raise LoadError(f"{where}: {operand.name} splits the form and is also in the operand list")
            operands.append((self.renderers.of(operand, where).operand(operand, context), operand))
        listed = {operand.name for _, operand in operands}
        for operand in form.operands():
            if operand.name not in choices and operand.name not in listed:
                raise LoadError(f"{where}: the TableGen generator has no place for {operand.name}, which is not listed")
        widths = {
            name: variant.encoding.run(letter).width
            for letter, found in form.fields.labelled()
            for name in [found.name]
        }
        body = [
            f"bits<{widths[operand.name] if context.place(operand) is Place.FIELD else 0}> {operand.name};"
            for _, operand in operands
        ]
        body += _lets(header, widths)
        predicates = [self.features.predicate(field) for field in form.requirements]
        if predicates:
            body.append(f"let Predicates = [{', '.join(predicates)}];")
        text = mnemonic + (" " + ", ".join("$" + operand.name for _, operand in operands) if operands else "")
        name = "_".join(
            [identifier(instruction.identity), str(form_index), str(variant_index)]
            + [identifier(choice.name) for choice in choices.values()]
        )
        ins = dag("ins", [f"{kind}:${operand.name}" for kind, operand in operands])
        return Record(name, [f"{header_class(len(header))}<(outs), {ins}, {string(text)}>"], body)


def header_class(bits: int) -> str:
    return f"BedrockInst{bits}"


def header_classes(widths: set[int]) -> str:
    """The instruction class of each opcode header length; bits<n> takes only a literal n."""
    return "".join(
        f"\nclass {header_class(width)}<dag outs, dag ins, string asm> : BedrockInst<outs, ins, asm> {{\n"
        f"  let Size = {width // 8};\n  field bits<{width}> Inst;\n  field bits<{width}> SoftFail = 0;\n}}\n"
        for width in sorted(widths)
    )
