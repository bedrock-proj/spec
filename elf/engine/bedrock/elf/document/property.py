"""The program property tables: each property's type and merge rule, the bits of each set of bits and the values of
each set of values.
"""

from __future__ import annotations

from string import capwords

from bedrock.elf.property import ExtensionBit, FeatureBit, ProgramProperties
from bedrock.generator.document import Render
from bedrock.generator.latex import code, escape


def types(render: Render, properties: ProgramProperties) -> str:
    rows = sorted(
        (
            (prop.type, code(prop.name), escape(properties.merges[prop.merge].description), escape(prop.description))
            for data_set in [*properties.bit_sets, *properties.value_sets]
            for prop in data_set.properties
        ),
        key=lambda row: row[0],
    )
    return render.template(
        "property_types.tex.j2",
        properties=properties,
        rows=[(name, code(f"0x{value:08x}"), merge, meaning) for value, name, merge, meaning in rows],
    )


def bits(render: Render, properties: ProgramProperties) -> str:
    tables = []
    for bit_set in properties.bit_sets:
        rows = [(code(bit.name), str(number), _bit_meaning(bit)) for number, bit in enumerate(bit_set.bits)]
        tables.append((capwords(bit_set.name), [code(prop.name) for prop in bit_set.properties], rows))
    return render.template("property_bits.tex.j2", tables=tables)


def _bit_meaning(bit: FeatureBit | ExtensionBit) -> str:
    """What a feature bit says, or the extension that an extension bit names."""
    if isinstance(bit, FeatureBit):
        return escape(bit.description)
    return f"{code(bit.extension.get().name)} extension"


def values(render: Render, properties: ProgramProperties) -> str:
    """One table for each set of values: each value's name, its pr_data and its meaning."""
    tables = [
        (
            capwords(value_set.name),
            [code(prop.name) for prop in value_set.properties],
            [(code(named.name), str(named.value), escape(named.description)) for named in value_set.values],
        )
        for value_set in properties.value_sets
    ]
    return render.template("property_values.tex.j2", tables=tables)
