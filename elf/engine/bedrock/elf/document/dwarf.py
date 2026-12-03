"""The DWARF register number table: each declared entry, the reserved numbers between entries and after the last."""

from __future__ import annotations

from typing import assert_never

from bedrock.elf.abi import ElfSpec
from bedrock.elf.dwarf import (
    ControlRegisterNumbers,
    DwarfNumbers,
    EventReturnColumn,
    NumberEntry,
    RegisterNumbers,
    VendorNumbers,
)
from bedrock.generator.document import Render
from bedrock.generator.latex import escape


def numbers(render: Render, dwarf: DwarfNumbers, spec: ElfSpec) -> str:
    """Rows of numbers, registers and status, in number order."""
    rows: list[tuple[str, str, str]] = []
    following = 0
    for entry in sorted(dwarf.numbers, key=lambda entry: entry.number):
        count = entry.count(spec.registry)
        if entry.number > following:
            rows.append((_span(following, entry.number - 1), "none", "reserved"))
        rows.append((_span(entry.number, entry.number + count - 1), *_contents(entry, dwarf, spec)))
        following = entry.number + count
    rows.append((f"{following} and greater", "none", "reserved"))
    return render.template("dwarf_numbers.tex.j2", dwarf=dwarf, rows=rows)


def _contents(entry: NumberEntry, dwarf: DwarfNumbers, spec: ElfSpec) -> tuple[str, str]:
    """The registers and the status of an entry's row."""
    match entry:
        case RegisterNumbers():
            registers = entry.registers(spec.registry)
            status = [f"{entry.requires.get().name} extension present" if entry.requires is not None else "assigned"]
            if dwarf.return_address.get() in registers:
                status.append("CIE return-address register")
            shown = [rf"\texttt{{{escape(register.name)}}}" for register in registers]
            return (shown[0] if len(shown) == 1 else f"{shown[0]}--{shown[-1]}", "; ".join(status))
        case EventReturnColumn():
            return ("none", "event return-address column")
        case VendorNumbers():
            return ("none", "vendor extensions")
        case ControlRegisterNumbers():
            return ("control registers", f"{entry.number} plus the selector")
        case _:
            assert_never(entry)


def _span(first: int, last: int) -> str:
    return str(first) if first == last else f"{first}--{last}"
