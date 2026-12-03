"""The DWARF register number table: each declared entry, the reserved numbers between entries and after the last."""

from __future__ import annotations

from bedrock.elf.abi import ElfSpec
from bedrock.elf.dwarf import DwarfNumbers
from bedrock.generator.document import Render
from bedrock.generator.latex import escape


def numbers(render: Render, dwarf: DwarfNumbers, spec: ElfSpec) -> str:
    """Rows of numbers, registers and status, in number order. A register of an extension shows the extension."""
    names = {unit.path: unit.name for unit in spec.isa.extensions}
    rows: list[tuple[str, str, str]] = []
    following = 0
    for entry in sorted(dwarf.numbers, key=lambda entry: entry.number):
        registers = entry.registers(spec.registry)
        if entry.number > following:
            rows.append((_span(following, entry.number - 1), "none", "reserved"))
        status = ["assigned"]
        owner = spec.registry.origin(registers[0].path)
        if owner in names:
            status = [f"{names[owner]} extension"]
        if dwarf.return_address.get() in registers:
            status.append("CIE return-address register")
        shown = [rf"\texttt{{{escape(register.name)}}}" for register in registers]
        rows.append(
            (
                _span(entry.number, entry.number + len(registers) - 1),
                shown[0] if len(shown) == 1 else f"{shown[0]}--{shown[-1]}",
                "; ".join(status),
            )
        )
        following = entry.number + len(registers)
    rows.append((f"{following} and greater", "none", "reserved"))
    return render.template("dwarf_numbers.tex.j2", dwarf=dwarf, rows=rows)


def _span(first: int, last: int) -> str:
    return str(first) if first == last else f"{first}--{last}"
