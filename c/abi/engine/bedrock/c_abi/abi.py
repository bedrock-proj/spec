"""Loading the C ABI: its declarations on top of the ELF ABI, whose relocations and the ISA's declarations they point at
by path.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from bedrock.c_abi.kinds import KINDS
from bedrock.elf.abi import ElfSpec, load_elf
from bedrock.loader.context import LoadContext
from bedrock.loader.kind import Kind
from bedrock.loader.layered import load_layer
from bedrock.loader.registry import Registry
from bedrock.spec import Spec

# The owner of every C ABI declaration: its path, and the directory of its files.
C_ABI = "c/abi"


@dataclass(frozen=True)
class CAbi:
    """What C ABI declarations are loaded under. It has no declaration file of its own."""

    path: str = C_ABI
    root: str = C_ABI


@dataclass
class CAbiSpec(Spec):
    elf: ElfSpec
    registry: Registry
    owner: CAbi
    contents: dict[Kind[CAbi, Any], Any] = field(default_factory=dict)

    def content[C](self, kind: Kind[CAbi, C]) -> C | None:
        return self.contents.get(kind)

    def own(self) -> list[Any]:
        """The C ABI's own declarations, in load order."""
        return [entity for entity in self.registry if self.registry.origin(entity.path) == self.owner.path]


def load_c_abi(spec_root: Path) -> CAbiSpec:
    """The ELF ABI (with the ISA), then the C ABI's declarations in the same registry. The C ABI sees the ELF ABI and
    every unit of the ISA.
    """
    elf = load_elf(spec_root)
    owner = CAbi()
    visible = {owner.path, elf.owner.path, *(unit.path for unit in elf.isa.units)}
    context = LoadContext(spec_root, registry=elf.registry, visible=lambda origin: visible)
    return CAbiSpec(elf, elf.registry, owner, load_layer(context, owner, KINDS))
