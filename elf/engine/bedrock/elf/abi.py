"""Loading the ELF ABI: its declarations on top of the ISA, whose declarations they point at by path."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from bedrock.elf.kinds import KINDS
from bedrock.elf.owner import ElfAbi
from bedrock.isa import IsaSpec, load_isa
from bedrock.loader.context import LoadContext
from bedrock.loader.kind import Kind
from bedrock.loader.layered import load_layer
from bedrock.loader.registry import Registry
from bedrock.spec import Spec
from bedrock.statement.assemble import Assembler


@dataclass
class ElfSpec(Spec):
    isa: IsaSpec
    registry: Registry
    owner: ElfAbi
    contents: dict[Kind[ElfAbi, Any], Any] = field(default_factory=dict)

    def content[C](self, kind: Kind[ElfAbi, C]) -> C | None:
        return self.contents.get(kind)

    def own(self) -> list[Any]:
        """The ELF ABI's own declarations, in load order."""
        return [entity for entity in self.registry if self.registry.origin(entity.path) == self.owner.path]


def load_elf(spec_root: Path) -> ElfSpec:
    """The ISA, then the ELF ABI's declarations in the same registry. The ELF ABI sees every unit of the ISA."""
    isa = load_isa(spec_root)
    owner = ElfAbi(Assembler(isa.registry))
    visible = {owner.path, *(unit.path for unit in isa.units)}
    context = LoadContext(spec_root, registry=isa.registry, visible=lambda origin: visible)
    return ElfSpec(isa, isa.registry, owner, load_layer(context, owner, KINDS))
