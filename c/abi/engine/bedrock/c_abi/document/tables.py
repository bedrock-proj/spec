"""The tables and the figure of the C ABI document, each from its declaration."""

from __future__ import annotations

from collections.abc import Iterable
from pathlib import Path

from bedrock.c_abi.atomic import AtomicLowering, InstructionLowering, Lowering, Pattern
from bedrock.c_abi.call_relocation import CallRelocations
from bedrock.c_abi.data_model import DataModel
from bedrock.c_abi.helper import Helper, HelperKind
from bedrock.c_abi.memory_order import COrders, Step
from bedrock.c_abi.preservation import Preservation
from bedrock.c_abi.returns import Components, Indirect, InRegisters, ObjectBytes, Returns
from bedrock.c_abi.stack import Stack
from bedrock.collection import Collection
from bedrock.generator.document import Render
from bedrock.generator.latex import code, escape
from bedrock.loader.registry import Registry
from bedrock.register import Register
from bedrock.register.group import RegisterGroup
from bedrock.stack_record import StackRecord


def data_model(render: Render, model: DataModel) -> str:
    rows = [(code(name), layout.bits, layout.align) for name, layout in model.types.items()]
    return render.template("data_model.tex.j2", model=model, rows=rows)


def spans(registers: list[Register], registry: Registry) -> str:
    """The registers, each run of one numbered register declaration that follows in its group as first--last; "none"
    for no register. Registers of separate declarations (CS, DS) keep their names, which a range would hide.
    """
    if not registers:
        return "none"
    runs: list[list[Register]] = []
    for register in registers:
        if runs and _follows(runs[-1][-1], register, registry):
            runs[-1].append(register)
        else:
            runs.append([register])
    return ", ".join(
        code(run[0].name) if len(run) == 1 else f"{code(run[0].name)}--{code(run[-1].name)}" for run in runs
    )


def _follows(before: Register, register: Register, registry: Registry) -> bool:
    members = list(registry.parent(before, RegisterGroup).members)
    return (
        register.source_file == before.source_file
        and register in members
        and members.index(register) == members.index(before) + 1
    )


def preservation(render: Render, table: Preservation, registry: Registry) -> str:
    rows = [
        (escape(row.state), spans(row.volatile(registry), registry), spans(row.kept(registry), registry))
        for row in table.rows
    ]
    return render.template("preservation.tex.j2", table=table, rows=rows)


def _rule(rule: InRegisters | Components | ObjectBytes | Indirect, table: Returns) -> str:
    if isinstance(rule, InRegisters):
        return ":".join(code(reference.get().name) for reference in reversed(rule.registers))
    if isinstance(rule, Components):
        return (
            f"real component in {code(rule.real.get().name)}; imaginary component in {code(rule.imaginary.get().name)}"
        )
    if isinstance(rule, ObjectBytes):
        held = " then ".join(code(reference.get().name) for reference in rule.registers)
        return f"object bytes in increasing address order in {held}"
    return f"sret buffer; its address in {code(table.sret_address.get().name)}"


def returns(render: Render, table: Returns) -> str:
    rows = [(escape(kind), _rule(rule, table)) for kind, rule in table.kinds.items()]
    return render.template("returns.tex.j2", table=table, rows=rows)


def helpers(render: Render, collection: Collection[object, Helper], kind: HelperKind) -> str:
    rows = [
        (escape(helper.operation), code(helper.name), code(str(helper.signature)))
        for helper in collection
        if helper.kind is kind
    ]
    titles = {
        HelperKind.INT128: r"\texttt{\_\_int128} Arithmetic and Shift Helpers",
        HelperKind.CONVERSION: r"\texttt{\_\_int128} and Floating-Point Conversion Helpers",
        HelperKind.COMPLEX: "Complex Arithmetic Helpers",
        HelperKind.BINARY128: "Binary128 Helpers",
    }
    return render.template("helpers.tex.j2", title=titles[kind], rows=rows)


def abbreviations(render: Render, model: DataModel) -> str:
    rows = [(code(short), code(full)) for short, full in model.abbreviations.items()]
    return render.template("abbreviations.tex.j2", rows=rows)


def call_relocations(render: Render, table: CallRelocations) -> str:
    texts = render.prose(table, "forms")
    rows = [(text.strip(), reference.get()) for text, reference in zip(texts, table.forms.values(), strict=True)]
    return render.template("call_relocations.tex.j2", table=table, rows=rows)


def _lowering(lowering: Lowering) -> str:
    instruction = code(lowering.instruction().name)
    if isinstance(lowering, InstructionLowering):
        return instruction
    if lowering.pattern is Pattern.ORDERED_ACCESS:
        return f"ordered {instruction} access"
    return f"loop of {instruction}"


def lowerings(render: Render, collection: Collection[object, AtomicLowering], title: str) -> str:
    rows = [
        (
            code(operation.name),
            _lowering(operation.lowering),
            ", ".join(_lowering(each) for each in operation.alternatives) or "none",
        )
        for operation in collection
    ]
    return render.template("lowerings.tex.j2", title=title, rows=rows)


def _steps(steps: Iterable[Step] | None, access: str) -> str:
    if steps is None:
        return "not allowed"
    words = [access if step == "access" else code(step.get().name) for step in steps]
    return "; ".join(words) or "no instruction"


def memory_orders(render: Render, table: COrders) -> str:
    rows = [
        (
            code(name),
            code(order.instruction_order.get().name),
            _steps(order.load, "load"),
            _steps(order.store, "store"),
            _steps(order.fence, "fence"),
        )
        for name, order in table.orders.items()
    ]
    return render.template("memory_orders.tex.j2", table=table, rows=rows)


def callee_entry(render: Render, record: StackRecord, stack: Stack) -> str:
    """The stack at the entry of a callee that a call with this return record entered: the record's slots, a word of
    padding at each word up to the first stack argument, and the first stack argument.
    """
    units, size = record.layout()
    pointer = escape(stack.pointer.get().name)
    rows = [(f"+{unit.offset}" if unit.offset else pointer, code(unit.name), not unit.offset) for unit in units]
    padding = [(f"+{offset}", "alignment padding") for offset in range(size, stack.first_argument, stack.word_bytes)]
    argument = [(f"+{stack.first_argument}", "first stack argument, if present")]
    title = f"Stack at Callee Entry with the {record.name.title()}"
    return render.template("callee_entry.tex.j2", title=title, rows=rows, padding=padding, argument=argument)


def listing(render: Render, file: Path) -> str:
    """An assembly source as code lines, each indent a fixed space."""
    lines = []
    for line in file.read_text().splitlines():
        body = line.lstrip(" ")
        indent = r"\hspace*{2em}" if len(body) < len(line) else ""
        lines.append(indent + escape(body))
    return render.template("listing.tex.j2", lines=lines)
