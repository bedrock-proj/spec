"""Loading the ELF ABI: its declarations on top of the ISA, whose declarations they point at by path."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from bedrock.elf.kinds import KINDS
from bedrock.isa import IsaSpec, load_isa
from bedrock.loader.context import LoadContext
from bedrock.loader.layered import LayeredSpec, load_layer

# The owner of every ELF ABI declaration: its path, and the directory of its files.
ELF = "elf"


@dataclass(frozen=True)
class ElfAbi:
    """What ELF ABI declarations are loaded under. It has no declaration file of its own."""

    path: str = ELF
    root: str = ELF


@dataclass(kw_only=True)
class ElfSpec(LayeredSpec[ElfAbi]):
    isa: IsaSpec


def load_elf(spec_root: Path) -> ElfSpec:
    """The ISA, then the ELF ABI's declarations in the same registry. The ELF ABI sees every unit of the ISA."""
    isa = load_isa(spec_root)
    owner = ElfAbi()
    visible = {owner.path, *(unit.path for unit in isa.units)}
    context = LoadContext(spec_root, registry=isa.registry, visible=lambda origin: visible)
    return ElfSpec(isa=isa, registry=isa.registry, owner=owner, contents=load_layer(context, owner, KINDS))
