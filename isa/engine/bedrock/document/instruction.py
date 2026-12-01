"""Instruction entries: what each mnemonic does, its forms' syntax, encodings and restrictions, and its prose."""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from enum import Enum
from typing import Any

from bedrock.collection import Collection
from bedrock.document.bit_diagram import Segment, diagram_rows
from bedrock.document.sail import Operation, SailReference, code, helper_label
from bedrock.ea.form import EaForm
from bedrock.errors import LoadError
from bedrock.generator.document import Render
from bedrock.instruction import Instruction
from bedrock.instruction.flags import FlagEffect
from bedrock.instruction.form import Form, FormVariant
from bedrock.instruction.kind import INSTRUCTIONS
from bedrock.instruction.operand import Operand
from bedrock.instruction.operand.ea import EaOperand
from bedrock.instruction.operand.fixed_size import FixedSizeOperand
from bedrock.instruction.operand.mixin.table_values import TableValuesMixin
from bedrock.instruction.operand.mixin.value_constraint import ValueConstraintMixin
from bedrock.instruction.operand.table import TableOperand
from bedrock.instruction.privilege import Privilege
from bedrock.instruction.syntax import SyntaxPlace
from bedrock.isa import IsaSpec
from bedrock.opcode_space.table import OpcodeSpaceTable
from bedrock.sail.generate import form_function, instruction_functions
from bedrock.value_set import ValueRange


@dataclass(frozen=True)
class InstructionSection:
    """A part an extension adds to instruction pages: render gives its LaTeX, or None for an instruction it says
    nothing about. A part in the fields comes after the FLAGS block; any other comes before the detailed semantics.
    """

    render: Callable[[Render, Instruction], str | None]
    in_fields: bool = False


@dataclass(frozen=True)
class Mark:
    """How a flag block shows one effect: its symbol in the table and what the legend line says it means."""

    symbol: str
    meaning: str


# The marks of the FLAGS block. A rule line follows the legend for each * field.
FLAG_MARKS = {
    FlagEffect.ZERO: Mark("0", "writes 0"),
    FlagEffect.ONE: Mark("1", "writes 1"),
    FlagEffect.UNCHANGED: Mark("–", "unchanged"),
    FlagEffect.COMPUTED: Mark("*", "writes the value its line below gives"),
    FlagEffect.COPIED: Mark("=", "writes the field of the same name of the value its line below gives"),
}


def flag_block[E: Enum](
    render: Render,
    register: str,
    write: Mapping[str, E],
    marks: Mapping[E, Mark],
    unchanged: E,
    lines: Mapping[str, str],
    copied: tuple[E, str | None] | None = None,
) -> str:
    """The effect of an instruction on a flags register: each field with the mark of its effect, a legend line for
    the marks the table shows, in the order of marks, and each line of lines in field order. The fields of the copied
    effect share one line, the source, at the place of the first of them. An instruction that leaves every field
    unchanged shows "Not affected." instead of the table.
    """
    if all(effect == unchanged for effect in write.values()):
        return render.template("flag_block.tex.j2", register=register, fields=None)
    shown = set(write.values())
    return render.template(
        "flag_block.tex.j2",
        register=register,
        fields=[(name, marks[effect].symbol) for name, effect in write.items()],
        legend=[marks[effect] for effect in marks if effect in shown],
        lines=_flag_lines(write, lines, copied),
    )


def _flag_lines[E: Enum](
    write: Mapping[str, E], lines: Mapping[str, str], copied: tuple[E, str | None] | None
) -> list[tuple[str, str]]:
    shared = [name for name, effect in write.items() if copied is not None and effect == copied[0]]
    found = []
    for name in write:
        if name in lines:
            found.append((name, lines[name]))
        elif shared and name == shared[0] and copied is not None and copied[1] is not None:
            found.append((", ".join(shared), copied[1]))
    return found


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


def supervisor(render: Render, instructions: Collection[Any, Instruction], spec: IsaSpec) -> str:
    """Every instruction of every unit that runs only in supervisor mode, by name."""
    found = [instruction for instruction in every_instruction(spec) if instruction.privilege is Privilege.SUPERVISOR]
    return render.template("instruction_list.tex.j2", instructions=sorted(found, key=lambda found: found.name))


def chosen_instructions(spec: IsaSpec, names: Sequence[str]) -> set[str]:
    """The named instructions, each by its name; a name no instruction has is an error."""
    known = {instruction.name for instruction in every_instruction(spec)}
    unknown = [name for name in names if name not in known]
    if unknown:
        raise LoadError(f"no instruction {', '.join(unknown)}")
    return set(names)


def entries(
    render: Render,
    instructions: Collection[Any, Instruction],
    sail: Callable[[], SailReference],
    sections: Sequence[InstructionSection] = (),
    chosen: set[str] | None = None,
) -> str:
    """The entry of each instruction of the collection, or of each one in chosen when it is given."""
    table = next(entity for entity in render.entities if isinstance(entity, OpcodeSpaceTable))
    events = {"relation": table.operand_relation_event.get().name, "reserved": table.reserved_value_event.get().name}
    operations = sail().operations
    return "\n".join(
        entry(render, instruction, events, sections, operations.get(instruction.path))
        for instruction in instructions
        if chosen is None or instruction.name in chosen
    )


def summary(
    render: Render,
    instructions: Collection[Any, Instruction],
    spec: IsaSpec,
    chosen: set[str] | None = None,
) -> str:
    """The Summary table of the instructions of the collection, or of the ones in chosen when it is given: each
    mnemonic, linked to its entry, and its description, in the order of the entries.
    """
    unit = next(unit for unit in spec.units if unit.content(INSTRUCTIONS) is instructions)
    caption = f"{'Base' if unit is spec.base else unit.name} Instructions Summary"
    shown = [instruction for instruction in instructions if chosen is None or instruction.name in chosen]
    return render.template("instruction_summary.tex.j2", caption=caption, instructions=shown)


def sail_helpers(
    render: Render,
    instructions: Collection[Any, Instruction],
    sail: Callable[[], SailReference],
    spec: IsaSpec,
    chosen: set[str] | None = None,
) -> str:
    """The Sail Helpers areas of the helpers that the Operation of any instruction calls, or of any instruction in
    chosen when it is given.
    """
    reference = sail()
    shown = {
        instruction.path for instruction in every_instruction(spec) if chosen is None or instruction.name in chosen
    }
    areas = reference.areas(operation for path, operation in reference.operations.items() if path in shown)
    return render.template(
        "sail_helpers.tex.j2",
        areas=[
            (
                area.title,
                [
                    (
                        None if entry.is_type else helper_label(entry.name),
                        entry.name,
                        code(entry.declaration),
                        render.expand((render.root / entry.prose).read_text(), entry.prose) if entry.prose else None,
                    )
                    for entry in area.entries
                ],
            )
            for area in areas
        ],
    )


def entry(
    render: Render,
    instruction: Instruction,
    events: dict[str, str],
    sections: Sequence[InstructionSection],
    operation: Operation | None,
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
        fields=[text for section in sections if section.in_fields and (text := section.render(render, instruction))],
        sections=[
            text for section in sections if not section.in_fields and (text := section.render(render, instruction))
        ],
        flags=flag_block(
            render,
            "FLAGS",
            instruction.flags.write,
            FLAG_MARKS,
            FlagEffect.UNCHANGED,
            instruction.flags.rules,
            (FlagEffect.COPIED, instruction.flags.source),
        ),
        # The Operation block: the body of the instruction's Sail function, when it has an instruction.sail.
        operation=None
        if operation is None
        else code(operation.body, [(use.start, use.end, helper_label(use.name)) for use in operation.uses]),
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
        "operands": [operand_line(instruction, letter, operand) for letter, operand in form.fields.labelled()]
        + [operand_line(instruction, "", operand) for operand in form.payload]
        + [operand_line(instruction, "", operand) for operand in form.fixed],
        "constraints": [line for operand in form.operands() if (line := constraint(operand, where)) is not None],
        "overlaps": [(overlap.operands[0].name, overlap.operands[1].name) for overlap in form.overlaps],
        "sums": [(limit.operands[0].name, limit.operands[1].name) for limit in form.sums],
        "requirements": [field.name for field in form.requirements],
        # The Sail function that the form calls, when the forms of the instruction call more than one.
        "operation": form_function(instruction, form) if len(instruction_functions(instruction)) > 1 else None,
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
        listed = [name.get().written(widths, payload) for name in form.syntax_order]
        lines.append(text + (" " + ", ".join(listed) if listed else ""))
    return lines + [alias.name + line[len(instruction.name) :] for alias in instruction.aliases for line in lines]


def bit_rows(
    form: Form, variant: FormVariant, abbreviations: list[tuple[str, str]]
) -> list[tuple[int, list[list[Segment]]]]:
    """The opcode space byte by byte, in rows of at most eight bytes: (first byte, bytes). Payloads follow the
    opcode space and are not drawn.
    """
    return diagram_rows(form.opcode_space.get().framing.text + variant.encoding.text, abbreviations)


def operand_line(instruction: Instruction, letter: str, operand: Operand) -> tuple[str, str, str]:
    """The operand's Field table row: its letter, its name and its kind followed by its role in the instruction."""
    role = instruction.role(operand)
    return letter, operand.name, operand.summary() + (f". {role}" if role is not None else "")


def constraint(operand: Operand, where: str) -> tuple[str, str, str] | None:
    if isinstance(operand, EaOperand) and operand.exclude:
        forms: list[EaForm] = [form.get() for form in operand.exclude]
        return operand.name, "excludes", ", ".join(form.name for form in forms)
    if isinstance(operand, ValueConstraintMixin) and (operand.allowed or operand.excluded):
        relation, values = ("allows", operand.allowed) if operand.allowed else ("excludes", operand.excluded)
        assert values is not None
        text = ", ".join(
            f"{item.start:#x}..{item.end:#x}" if isinstance(item, ValueRange) else str(item) for item in values
        )
        return operand.name, relation, text
    return None
