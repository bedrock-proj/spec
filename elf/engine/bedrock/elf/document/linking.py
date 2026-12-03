"""The dynamic linking and TLS tables: the GOT reserved entries and the relaxation of the instructions that read a slot,
the forms of the PLT entry, the program properties and their bits, the TLS models, the thread control block, the TLS
descriptor and the relaxation of its sequences.
"""

from __future__ import annotations

from string import capwords

from bedrock.elf.abi import ElfSpec
from bedrock.elf.linking import GlobalOffsetTable, PltEntry, PltLayout
from bedrock.elf.property import FeatureBit, Merge, ProgramProperties
from bedrock.elf.slot_list import SlotList
from bedrock.elf.tls import ThreadControlBlock, TlsDescriptor, TlsModels
from bedrock.generator.document import Render
from bedrock.generator.latex import escape
from bedrock.instruction.assemble import Encoded

MERGES = {
    Merge.AND: "AND",
    Merge.OR: "OR",
    Merge.OR_AND: "OR-AND",
    Merge.EQUAL: "EQUAL",
}


def _code(text: str) -> str:
    return rf"\texttt{{{escape(text)}}}"


def _hex(data: bytes) -> str:
    return _code(data.hex(" "))


def _opcode(encoded: Encoded) -> bytes:
    """The bytes before the first payload."""
    return encoded.data[: encoded.payloads[0].offset] if encoded.payloads else encoded.data


def slots(render: Render, slot_list: SlotList, caption: str, indexed: bool) -> str:
    placed, size = slot_list.layout()
    rows = [
        (placed_slot.offset // 8, f"+0x{placed_slot.offset:02x}", slot)
        for placed_slot, slot in zip(placed, slot_list.slots, strict=True)
    ]
    return render.template("slots.tex.j2", slot_list=slot_list, caption=caption, indexed=indexed, rows=rows, size=size)


def got(render: Render, got: GlobalOffsetTable) -> str:
    return slots(render, got, "Global Offset Table Reserved Entries", True)


def got_relaxation(render: Render, got: GlobalOffsetTable, spec: ElfSpec) -> str:
    rows = []
    for relaxation in got.relaxations:
        original, _ = relaxation.relax(spec.registry, got.path)
        assert relaxation.original.relocation is not None and relaxation.relaxed.relocation is not None
        rows.append(
            (
                _code(relaxation.original.assembly),
                relaxation.original.relocation.get(),
                len(original.data),
                _code(relaxation.relaxed.assembly),
                relaxation.relaxed.relocation.get(),
            )
        )
    return render.template("got_relaxation.tex.j2", rows=rows)


def descriptor(render: Render, descriptor: TlsDescriptor) -> str:
    return slots(render, descriptor, "TLS Descriptor", False)


def tcb(render: Render, tcb: ThreadControlBlock) -> str:
    return slots(render, tcb, "Thread Control Block", False)


def _plt_rows(entry: PltEntry, layout: PltLayout) -> list[tuple[str, str, str]]:
    rows = []
    for offset, statement, encoded in layout.statements:
        rows.append((f"+0x{offset:02x}", _hex(_opcode(encoded)), _code(statement.assembly)))
        for payload in encoded.payloads:
            relocation = statement.relocation.get() if statement.relocation is not None else None
            use = f"{_code(payload.name)} field"
            if relocation is not None:
                use += rf" of \texttt{{{escape(relocation.name)}}} with addend {payload.offset}"
            rows.append((f"+0x{offset + payload.offset:02x}", f"{payload.bits // 8} bytes", use))
    rows.append(
        (
            f"+0x{layout.padding_offset:02x}",
            rf"{_hex(layout.padding.data)} $\times$ {layout.padding_count}",
            f"{_code(entry.padding)} padding",
        )
    )
    return rows


def plt(render: Render, entry: PltEntry, spec: ElfSpec) -> str:
    forms = [
        (escape(form.name[:1].upper() + form.name[1:]), _plt_rows(entry, entry.layout(spec.registry, form)))
        for form in entry.forms
    ]
    return render.template("plt.tex.j2", entry=entry, forms=forms)


def property_types(render: Render, properties: ProgramProperties) -> str:
    rows = sorted(
        (
            (prop.type, _code(prop.name), MERGES[prop.merge], escape(prop.description))
            for data_set in [*properties.bit_sets, *properties.value_sets]
            for prop in data_set.properties
        ),
        key=lambda row: row[0],
    )
    return render.template(
        "property_types.tex.j2",
        properties=properties,
        rows=[(name, _code(f"0x{value:08x}"), merge, meaning) for value, name, merge, meaning in rows],
    )


def property_bits(render: Render, properties: ProgramProperties) -> str:
    tables = []
    for bit_set in properties.bit_sets:
        rows = [
            (
                _code(bit.name),
                str(number),
                escape(bit.description)
                if isinstance(bit, FeatureBit)
                else rf"\texttt{{{escape(bit.extension.get().name)}}} extension",
            )
            for number, bit in enumerate(bit_set.bits)
        ]
        tables.append((capwords(bit_set.name), [_code(prop.name) for prop in bit_set.properties], rows))
    return render.template("property_bits.tex.j2", tables=tables)


def property_values(render: Render, properties: ProgramProperties) -> str:
    """One table for each set of values: each value's name, its pr_data and its meaning."""
    tables = [
        (
            capwords(value_set.name),
            [_code(prop.name) for prop in value_set.properties],
            [(_code(named.name), str(named.value), escape(named.description)) for named in value_set.values],
        )
        for value_set in properties.value_sets
    ]
    return render.template("property_values.tex.j2", tables=tables)


def models(render: Render, models: TlsModels) -> str:
    rows = [(escape(model.name), [ref.get() for ref in model.relocations]) for model in models.models]
    return render.template("tls_models.tex.j2", models=models, rows=rows)


def relaxation(render: Render, descriptor: TlsDescriptor, spec: ElfSpec) -> str:
    rows = []
    for sequence in descriptor.sequences:
        relaxed = sequence.relax(spec.registry, descriptor.path)
        assert sequence.descriptor.relocation is not None and sequence.relaxed.relocation is not None
        rows.append(
            (
                sequence.descriptor.relocation.get(),
                f"{_code(sequence.descriptor.assembly)}, {_code(sequence.call.assembly)}",
                relaxed.length,
                _code(f"LEN {relaxed.length}, {sequence.relaxed.assembly}"),
                sequence.relaxed.relocation.get(),
            )
        )
    return render.template("tls_relaxation.tex.j2", rows=rows)
