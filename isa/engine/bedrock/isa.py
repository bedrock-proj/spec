"""Loading the ISA: the base, the extensions and what each unit declares."""

from __future__ import annotations

import importlib
import sys
from dataclasses import dataclass
from pathlib import Path
from types import ModuleType
from typing import Any

from bedrock.collection import Collection
from bedrock.collection.layout.directory import DirectoryLayout
from bedrock.ea.form import EaForm
from bedrock.ea.update import UpdateAmount
from bedrock.errors import LoadError
from bedrock.instruction.operand import Operand
from bedrock.key.name import Name
from bedrock.key.scope import CollectionScope
from bedrock.loader.context import LoadContext
from bedrock.loader.element import members, place_element
from bedrock.loader.family import Family, kind_literal
from bedrock.loader.kind import Kind
from bedrock.loader.pipeline import load_owners
from bedrock.loader.registration import check_collection
from bedrock.loader.registry import Registry
from bedrock.opcode_space.table import OpcodeSpaceTable
from bedrock.operand_table import OperandTable
from bedrock.path import child_path
from bedrock.register.role import RegisterRole
from bedrock.register.width import WidthRule
from bedrock.schema_extension import SchemaExtension
from bedrock.spec import Spec
from bedrock.unit import ExtensionUnit, Unit

# The base unit's path and the directory of its files.
BASE = "isa"
BASE_MODULE = "bedrock.base"
# An extension's engine code is isa/extensions/<dir>/engine/bedrock/<dir>/, entered through extension.py.
ENGINE_PART = "extension"
EXTENSIONS = DirectoryLayout("extensions", "extension", "extension")
ExtensionCollection = Collection[Name[CollectionScope], ExtensionUnit]


@dataclass
class IsaSpec(Spec):
    """The units, the registry of their declarations, and the families that their engine code contributed to, which a
    specification loaded on top of the ISA looks members up in (the operand kind of an ELF relocation place).
    """

    base: Unit
    extensions: Collection[Any, ExtensionUnit]
    registry: Registry
    families: dict[type, Family[Any]]

    @property
    def units(self) -> tuple[Unit, ...]:
        return (self.base, *self.extensions)


def _unit[U: Unit](context: LoadContext, model: type[U], relative: str, directory: str, path: str | None) -> U:
    """The base has path isa; an extension has path isa/extensions/<name>. A unit is its own owner."""
    unit = context.validate(model, context.read(relative) or {}, relative, BASE)
    own = BASE if path is None else child_path(path, unit.identity)
    place_element(context, unit, own, own, None, directory, relative)
    return unit


def _visible(base: Unit, units: tuple[Unit, ...]) -> dict[str, set[str]]:
    """Each unit sees itself, the base and the units it depends on, transitively."""
    return {unit.path: {unit.path, base.path, *(found.path for found in unit.dependencies())} for unit in units}


def _engine(spec_root: Path, unit: Unit) -> ModuleType | None:
    """An extension's engine module; None when it has no engine directory."""
    engine = spec_root / unit.root / "engine"
    if not engine.is_dir():
        return None
    if str(engine) not in sys.path:
        sys.path.append(str(engine))
    return unit.engine_module(ENGINE_PART)


def _contribute(context: LoadContext, origin: str, items: Any) -> None:
    """Puts each contribution of an engine module into the family of its root type."""
    for item in items:
        if isinstance(item, Kind):
            context.family(Kind).add(origin, item.name, item)
        elif isinstance(item, SchemaExtension):
            for name in item.fields:
                context.family(SchemaExtension).add(origin, (item.target.__name__, name), item)
        elif isinstance(item, UpdateAmount):
            context.family(UpdateAmount).add(origin, item.name, item)
        elif isinstance(item, RegisterRole):
            context.family(RegisterRole).add(origin, item.name, item)
        elif isinstance(item, WidthRule):
            context.family(WidthRule).add(origin, item.name, item)
        elif isinstance(item, type) and issubclass(item, EaForm):
            context.family(EaForm).add(origin, kind_literal(item), item)
        elif isinstance(item, type) and issubclass(item, OperandTable):
            context.family(OperandTable).add(origin, kind_literal(item), item)
        elif isinstance(item, type) and issubclass(item, Operand):
            for place in item.places:
                context.family(Operand).add(origin, (place, item.kind_name()), item)
        else:
            raise LoadError(f"{origin}: engine code contributes {item!r}, which no family takes")


def load_isa(spec_root: Path) -> IsaSpec:
    return _load(spec_root, check=True)


def read_isa(spec_root: Path) -> IsaSpec:
    """The declarations with their references resolved, before the checks of load_isa: a declaration that only a
    check rejects (an encoding whose fields have the wrong widths) still reads.
    """
    return _load(spec_root, check=False)


def _load(spec_root: Path, *, check: bool) -> IsaSpec:
    context = LoadContext(spec_root)
    base = _unit(context, Unit, "isa/base.yaml", BASE, None)
    extensions: Collection[Any, ExtensionUnit] = Collection((), ())
    extensions.path, extensions.layout = child_path(BASE, "extensions"), EXTENSIONS
    if context.exists(EXTENSIONS.listing_file(BASE)):
        for directory, relative in members(context, EXTENSIONS, BASE):
            unit = _unit(context, ExtensionUnit, relative, directory, extensions.path)
            extensions.add(unit, unit.identity)
    units = (base, *extensions)

    if base.depends:
        raise LoadError(f"{base.path}: the base has no depends")
    for unit in units:
        for dependency in unit.depends:
            try:
                dependency.resolve(context.registry.get(dependency.path))
            except LoadError as error:
                raise LoadError(f"{unit.path}: depends on {error}") from None
    visible = _visible(base, units)
    context.visible = lambda origin: visible.get(origin, {origin})

    _contribute(context, base.path, importlib.import_module(BASE_MODULE).CONTRIBUTIONS)
    for unit in extensions:
        module = _engine(spec_root, unit)
        if module is not None:
            _contribute(context, unit.path, getattr(module, "CONTRIBUTIONS", ()))

    kinds: list[tuple[str, Kind[Unit, Any]]] = [(origin, kind) for origin, _, kind in context.family(Kind).items()]
    contents = load_owners(context, units, kinds, check=check)
    for unit in units:
        unit._contents = contents[unit.path]
    spec = IsaSpec(base, extensions, context.registry, context.families)
    if check:
        context.registry.one(OpcodeSpaceTable)
        check_collection(context, spec.extensions, ExtensionCollection, None, spec.extensions.path)
    return spec
