"""An entry of the DWARF register numbering: the first number of a run and what the run stands for."""

from typing import Annotated

from pydantic import Discriminator, Tag

from bedrock.declaration.key_discriminator import KeyDiscriminator
from bedrock.elf.declaration.dwarf.number.column import DwarfColumnNumberDeclaration
from bedrock.elf.declaration.dwarf.number.control_register import DwarfControlRegisterNumberDeclaration
from bedrock.elf.declaration.dwarf.number.register import DwarfRegisterNumberDeclaration
from bedrock.elf.declaration.dwarf.number.vendor import DwarfVendorNumberDeclaration

type DwarfNumberDeclaration = Annotated[
    Annotated[DwarfRegisterNumberDeclaration, Tag("registers")]
    | Annotated[DwarfColumnNumberDeclaration, Tag("column")]
    | Annotated[DwarfVendorNumberDeclaration, Tag("vendor_numbers")]
    | Annotated[DwarfControlRegisterNumberDeclaration, Tag("control_registers")],
    Discriminator(
        KeyDiscriminator(
            {
                "registers": DwarfRegisterNumberDeclaration,
                "column": DwarfColumnNumberDeclaration,
                "vendor_numbers": DwarfVendorNumberDeclaration,
                "control_registers": DwarfControlRegisterNumberDeclaration,
            }
        )
    ),
]
