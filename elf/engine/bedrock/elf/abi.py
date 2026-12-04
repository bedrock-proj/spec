"""Loading the ELF ABI: its declarations on top of the ISA, whose declarations they point at by path."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from bedrock.elf.kinds import KINDS
from bedrock.elf.owner import ElfAbi
from bedrock.isa import IsaSpec
from bedrock.loader.context import LoadContext
from bedrock.loader.layered import LayeredSpec, layer_registry, load_layer
from bedrock.statement.assemble import Assembler


@dataclass(kw_only=True)
class ElfSpec(LayeredSpec[ElfAbi]):
    isa: IsaSpec


def load_elf(spec_root: Path, isa: IsaSpec) -> ElfSpec:
    """The ELF ABI's declarations under spec_root, in a registry that also holds isa's; isa keeps only its own. The
    ELF ABI sees every unit of the ISA and the members that each contributed to a family.
    """
    owner = ElfAbi(Assembler(isa.registry))
    visible = {owner.path, *(unit.path for unit in isa.units)}
    registry = layer_registry(isa.registry)
    context = LoadContext(spec_root, registry=registry, families=dict(isa.families), visible=lambda origin: visible)
    return ElfSpec(isa=isa, registry=registry, owner=owner, contents=load_layer(context, owner, KINDS))
