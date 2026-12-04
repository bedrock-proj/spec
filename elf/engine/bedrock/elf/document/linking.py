"""The dynamic linking tables: the GOT reserved entries and the relaxation of the instructions that read a slot, and
the forms of the PLT entry.
"""

from __future__ import annotations

from bedrock.bits import BYTE
from bedrock.elf.abi import ElfSpec
from bedrock.elf.document.slot_list import slots
from bedrock.elf.linking import GlobalOffsetTable, PltEntry, PltLayout
from bedrock.generator.document import Render
from bedrock.generator.latex import code, escape
from bedrock.statement.assemble import Encoded


def _hex(data: bytes) -> str:
    return code(data.hex(" "))


def _opcode(encoded: Encoded) -> bytes:
    """The bytes before the first payload."""
    return encoded.data[: encoded.payloads[0].offset] if encoded.payloads else encoded.data


def got(render: Render, got: GlobalOffsetTable) -> str:
    return slots(render, got, "Global Offset Table Reserved Entries", True)


def got_relaxation(render: Render, got: GlobalOffsetTable, spec: ElfSpec) -> str:
    rows = []
    for relaxation in got.relaxations:
        original, _ = relaxation.relax(spec.owner.assembler, got.path)
        assert relaxation.original.relocation is not None and relaxation.relaxed.relocation is not None
        rows.append(
            (
                code(relaxation.original.assembly),
                relaxation.original.relocation.get(),
                len(original.data),
                code(relaxation.relaxed.assembly),
                relaxation.relaxed.relocation.get(),
            )
        )
    return render.template("got_relaxation.tex.j2", rows=rows)


def _plt_rows(entry: PltEntry, layout: PltLayout) -> list[tuple[str, str, str]]:
    rows = []
    for offset, statement, encoded in layout.statements:
        rows.append((f"+0x{offset:02x}", _hex(_opcode(encoded)), code(statement.assembly)))
        for payload in encoded.payloads:
            relocation = statement.relocation.get() if statement.relocation is not None else None
            use = f"{code(payload.name)} field"
            if relocation is not None:
                use += f" of {code(relocation.name)} with addend {payload.offset}"
            rows.append((f"+0x{offset + payload.offset:02x}", f"{payload.bits // BYTE} bytes", use))
    rows.append(
        (
            f"+0x{layout.padding_offset:02x}",
            rf"{_hex(layout.padding.data)} $\times$ {layout.padding_count}",
            f"{code(entry.padding)} padding",
        )
    )
    return rows


def plt(render: Render, entry: PltEntry, spec: ElfSpec) -> str:
    forms = [
        (escape(form.name[:1].upper() + form.name[1:]), _plt_rows(entry, entry.layout(spec.owner.assembler, form)))
        for form in entry.forms
    ]
    return render.template("plt.tex.j2", entry=entry, forms=forms)
