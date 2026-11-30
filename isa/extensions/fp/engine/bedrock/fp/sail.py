"""FP's part of the Sail model: the encoding that each constant of a constant table gives in each format."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from bedrock.fp.constant import FloatConstantTable
from bedrock.isa import IsaSpec

HELPER = '$[sail_helper "Floating-Point Constants"]'


def declarations(spec: IsaSpec, table_type: Callable[[Any], str]) -> list[str]:
    """For each constant table, <type>_encoding(id, width): the S encoding when width is 32 and the D encoding when it
    is 64, as the rows of the table give them.
    """
    lines: list[str] = []
    for table in spec.registry:
        if not isinstance(table, FloatConstantTable):
            continue
        name = table_type(table)
        lines += [
            HELPER,
            f"val {name}_encoding : forall 'n, 'n in {{32, 64}}. ({name}, int('n)) -> bits('n)",
            f"function {name}_encoding(id, width) = match id {{",
            *(
                f"  {name}_{row.names()[0]} => if width == 32 then 0x{row.s:08X} else 0x{row.d:016X},"
                for row in table.rows
            ),
            "}",
            "",
        ]
    return lines
