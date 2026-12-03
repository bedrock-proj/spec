"""The ELF header tables: the e_ident values, the machine and flags, and the header sizes."""

from __future__ import annotations

from bedrock.elf.header import Header, OsAbi
from bedrock.generator.document import Render


def identification(render: Render, header: Header) -> str:
    rows = [
        (field, (value.default, value.gnu) if isinstance(value, OsAbi) else (str(value),))
        for field, value in header.identification
    ]
    return render.template(
        "elf_values.tex.j2", caption="ELF Identification Values", heads=("e_ident Field", "Value"), rows=rows
    )


def fields(render: Render, header: Header) -> str:
    rows = [
        ("e_machine", (f"{header.machine.name} (0x{header.machine.value:04x})",)),
        ("e_flags", (f"0x{header.flags:x}" if header.flags else "0",)),
    ]
    return render.template("elf_values.tex.j2", caption="ELF Header Values", heads=("Header Field", "Value"), rows=rows)


def sizes(render: Render, header: Header) -> str:
    rows = [(field, (str(value),)) for field, value in header.sizes]
    return render.template("elf_values.tex.j2", caption="ELF Header Sizes", heads=("Header Field", "Bytes"), rows=rows)
