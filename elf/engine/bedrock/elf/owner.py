"""What the ELF ABI declarations are loaded under."""

from __future__ import annotations

from dataclasses import dataclass

from bedrock.statement.assemble import Assembler

# The owner of every ELF ABI declaration: its path, and the directory of its files.
ELF = "elf"


@dataclass(frozen=True)
class ElfAbi:
    """What ELF ABI declarations are loaded under. It has no declaration file of its own. assembler encodes the
    instruction statements that the declarations write, with the instructions of the ISA.
    """

    assembler: Assembler
    path: str = ELF
    root: str = ELF
