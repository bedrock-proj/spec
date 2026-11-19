"""Instruction entries: what each mnemonic does, its forms' syntax, encodings and restrictions, and its prose."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Any

from bedrock.collection import Collection
from bedrock.document.bit_diagram import Segment, diagram_rows
from bedrock.ea.form import EaForm
from bedrock.generator.document import Render
from bedrock.instruction import Instruction
from bedrock.instruction.form import Form, FormVariant
from bedrock.instruction.kind import INSTRUCTIONS
from bedrock.instruction.operand import Operand
from bedrock.instruction.operand.ea import EaOperand
from bedrock.instruction.operand.fixed_size import FixedSizeOperand
from bedrock.instruction.operand.mixin.table_values import TableValuesMixin
from bedrock.instruction.operand.mixin.value_constraint import ValueConstraintMixin
from bedrock.instruction.operand.table import TableOperand
from bedrock.instruction.syntax import SyntaxPlace
from bedrock.isa import IsaSpec
from bedrock.opcode_space.table import OpcodeSpaceTable
from bedrock.value_set import ValueRange


@dataclass(frozen=True)
class InstructionSection:
    """A part an extension adds to instruction pages, before the detailed semantics: render gives its LaTeX, or None
    for an instruction it says nothing about.
    """

    render: Callable[[Render, Instruction], str | None]


def every_instruction(spec: IsaSpec) -> list[Instruction]:
    """Every instruction of the base and the extensions, in unit and instruction order."""
    return [instruction for unit in spec.units for instruction in unit.content(INSTRUCTIONS) or ()]


def table_users(spec: IsaSpec, table: object) -> list[Instruction]:
    """Every instruction of every unit with an operand that selects a value of the table, by name."""
    found = [
        instruction
        for instruction in every_instruction(spec)
        if any(
            isinstance(operand, TableOperand) and operand.table.get() is table
            for form in instruction.forms
            for operand in form.operands()
        )
    ]
    return sorted(found, key=lambda found: found.name)


def entries(
    render: Render, instructions: Collection[Any, Instruction], sections: Sequence[InstructionSection] = ()
) -> str:
    table = next(entity for entity in render.entities if isinstance(entity, OpcodeSpaceTable))
    events = {"relation": table.operand_relation_event.get().name, "reserved": table.reserved_value_event.get().name}
    return "\n".join(entry(render, instruction, events, sections) for instruction in instructions)


def entry(
    render: Render, instruction: Instruction, events: dict[str, str], sections: Sequence[InstructionSection]
) -> str:
    forms = [form_view(instruction, form, index) for index, form in enumerate(instruction.forms)]
    # Every form's CPUID requirement once with the instruction when they match, else with each form.
    shared = {tuple(form["requirements"]) for form in forms}
    requirements = list(shared.pop()) if len(shared) == 1 else []
    if requirements:
        for form in forms:
            form["requirements"] = []
    return render.template(
        "instruction.tex.j2",
        instruction=instruction,
        forms=forms,
        syntax=list(dict.fromkeys(line for form in forms for line in form["syntax"])),
        events=events,
        requirements=requirements,
        sections=[text for section in sections if (text := section.render(render, instruction)) is not None],
        flags_changed=any(effect != "unchanged" for effect in instruction.flags.values()),
        prose=render.prose(instruction),
    )


def form_view(instruction: Instruction, form: Form, index: int) -> dict[str, Any]:
    where = f"{instruction.path} form {index}"
    abbreviations: list[tuple[str, str]] = []
    rows = [bit_rows(form, variant, abbreviations) for variant in form.variants]
    return {
        "syntax": syntax(instruction, form, where),
        "rows": rows,
        "abbreviations": abbreviations,
        "operands": [operand_line(letter, operand) for letter, operand in form.fields.labelled()]
        + [operand_line("", operand) for operand in form.payload]
        + [operand_line("", operand) for operand in form.implicit],
        "constraints": [line for operand in form.operands() if (line := constraint(operand, where)) is not None],
        "overlaps": [(overlap.operands[0].name, overlap.operands[1].name) for overlap in form.overlaps],
        "sums": [(limit.operands[0].name, limit.operands[1].name) for limit in form.sums],
        "requirements": [field.name for field in form.requirements],
    }


def syntax(instruction: Instruction, form: Form, where: str) -> list[str]:
    """The assembler syntax of each variant: the mnemonic and its suffixes, then each listed operand as its type
    writes it (Rn, imm6, <ea>, <imm16s>), one line per variant.
    """
    text = instruction.name
    for operand in form.operands():
        place = operand.syntax_place
        if isinstance(operand, FixedSizeOperand):
            text += "." + operand.size.get().name
        elif place is SyntaxPlace.SUFFIX and isinstance(operand, TableValuesMixin):
            text += ".{" + "|".join(operand.allowed_names(where)) + "}"
        elif place is SyntaxPlace.ORDER:
            text += "/" + operand.name
    lines = []
    for variant in form.variants:
        widths = {operand.name: variant.encoding.run(letter).width for letter, operand in form.fields.labelled()}
        widths.update(variant.bits)
        payload = {operand.name for operand in form.payload}
        listed = [_written(name.get(), widths.get(name.name), payload) for name in form.syntax_order]
        lines.append(text + (" " + ", ".join(listed) if listed else ""))
    return lines


def _written(operand: Operand, bits: int | None, payload: set[str]) -> str:
    """A payload operand in angle brackets (<imm16s>); a field or implicit one as its notation (imm6, Rn)."""
    text = operand.notation(bits)
    return f"<{text}>" if operand.name in payload else text


def bit_rows(
    form: Form, variant: FormVariant, abbreviations: list[tuple[str, str]]
) -> list[tuple[int, list[list[Segment]]]]:
    """The opcode space byte by byte, in rows of at most eight bytes: (first byte, bytes). Payloads follow the
    opcode space and are not drawn.
    """
    return diagram_rows(form.opcode_space.get().framing.text + variant.encoding.text, abbreviations)


def operand_line(letter: str, operand: Operand) -> tuple[str, str, str]:
    return letter, operand.name, operand.summary()


def constraint(operand: Operand, where: str) -> tuple[str, str, str, str] | None:
    if isinstance(operand, EaOperand) and operand.exclude:
        forms: list[EaForm] = [form.get() for form in operand.exclude]
        reason = operand.reason.get().description if operand.reason is not None else ""
        return operand.name, "excludes", ", ".join(form.name for form in forms), reason
    if isinstance(operand, ValueConstraintMixin) and (operand.allowed or operand.excluded):
        relation, values = ("allows", operand.allowed) if operand.allowed else ("excludes", operand.excluded)
        assert values is not None
        text = ", ".join(
            f"{item.start:#x}..{item.end:#x}" if isinstance(item, ValueRange) else str(item) for item in values
        )
        reason = operand.reason.get().description if operand.reason is not None else ""
        return operand.name, relation, text, reason
    return None
