"""Loading the ELF ABI: its declarations on top of the ISA, whose declarations they point at by path."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from bedrock.collection import Collection
from bedrock.elf.kinds import KINDS
from bedrock.entity import spread_tbd
from bedrock.isa import IsaSpec, load_isa
from bedrock.loader.context import LoadContext
from bedrock.loader.kind import CollectionKind, Kind, check_prose
from bedrock.loader.references import resolve_all
from bedrock.loader.registration import check_collection, check_keys
from bedrock.loader.registry import Registry
from bedrock.spec import Spec

# The owner of every ELF ABI declaration: its path, and the directory of its files.
ELF = "elf"


@dataclass(frozen=True)
class ElfAbi:
    """What ELF ABI declarations are loaded under. It has no declaration file of its own."""

    path: str = ELF
    root: str = ELF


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
    owner = ElfAbi()
    visible = {owner.path, *(unit.path for unit in isa.units)}
    context = LoadContext(spec_root, registry=isa.registry, visible=lambda origin: visible)
    spec = ElfSpec(isa, isa.registry, owner)
    for kind in KINDS:
        content = kind.load(context, owner)
        if content is not None:
            spec.contents[kind] = content
    resolve_all(context)
    spread_tbd(spec.own())
    check_prose(context)
    for kind, content in spec.contents.items():
        if isinstance(kind, CollectionKind):
            check_collection(context, content, kind.annotation, owner, content.path)
        elif not isinstance(content, Collection):
            check_keys(context, content, content.path, owner)
    for kind, content in spec.contents.items():
        kind.check(context, owner, content)
    return spec
