"""Loading the ISA: the base, the extensions and what each unit declares."""

from __future__ import annotations

import importlib
import sys
from dataclasses import dataclass
from pathlib import Path
from types import ModuleType
from typing import Any, get_args

from bedrock.collection import Collection
from bedrock.collection.layout.directory import DirectoryLayout
from bedrock.cpuid.field import CpuidField
from bedrock.ea.form import EaForm
from bedrock.ea.update import UpdateAmount
from bedrock.entity import spread_tbd
from bedrock.errors import LoadError
from bedrock.instruction.operand import Operand
from bedrock.key.name import Name
from bedrock.key.scope import CollectionScope
from bedrock.loader.context import LoadContext
from bedrock.loader.kind import CollectionKind, Kind, apply_additions, bind_prose, check_prose, check_value_tables
from bedrock.loader.references import resolve_all
from bedrock.loader.registration import check_collection, check_keys, register
from bedrock.loader.registry import Registry
from bedrock.operand_table import OperandTable
from bedrock.register.width import WidthRule
from bedrock.schema_extension import SchemaExtension
from bedrock.spec import Spec
from bedrock.statement.ties import check_ties
from bedrock.unit import Unit

BASE_MODULE = "bedrock.base"
# An extension's engine code is isa/extensions/<dir>/engine/bedrock/<dir>/, entered through extension.py.
EXTENSION_MODULE = "bedrock.{directory}.extension"
EXTENSIONS = DirectoryLayout("extensions", "extension", "extension")
ExtensionCollection = Collection[Name[CollectionScope], Unit]

Unit.model_rebuild(_types_namespace={"CpuidField": CpuidField})


@dataclass
class IsaSpec(Spec):
    base: Unit
    extensions: Collection[Any, Unit]
    registry: Registry
    # Each width rule an engine contributes, by its name (the width a register group states).
    width_rules: dict[str, WidthRule]

    @property
    def units(self) -> tuple[Unit, ...]:
        return (self.base, *self.extensions)


def _unit(context: LoadContext, relative: str, directory: str, path: str | None) -> Unit:
    """The base has path isa; an extension has path isa/extensions/<name>. A unit is its own owner."""
    unit = context.validate(Unit, context.read(relative) or {}, relative, "isa")
    own = "isa" if path is None else f"{path}/{unit.identity}"
    register(context, unit, own, own)
    bind_prose(context, unit, directory, relative)
    unit._root = directory
    return unit


def _visible(base: Unit, units: tuple[Unit, ...]) -> dict[str, set[str]]:
    """Each unit sees itself, the base and the units it depends on, transitively."""
    seen: dict[str, set[str]] = {}
    for unit in units:
        paths = {unit.path, base.path}
        pending = [unit]
        while pending:
            for dependency in pending.pop().depends:
                target = dependency.get()
                if target.path not in paths:
                    paths.add(target.path)
                    pending.append(target)
        seen[unit.path] = paths
    return seen


def _engine(spec_root: Path, unit: Unit) -> ModuleType | None:
    """An extension's engine module; None when it has no engine directory."""
    engine = spec_root / unit.root / "engine"
    if not engine.is_dir():
        return None
    if str(engine) not in sys.path:
        sys.path.append(str(engine))
    return importlib.import_module(EXTENSION_MODULE.format(directory=Path(unit.root).name))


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
        elif isinstance(item, WidthRule):
            context.family(WidthRule).add(origin, item.name, item)
        elif isinstance(item, type) and issubclass(item, EaForm):
            (kind,) = get_args(item.model_fields["kind"].annotation)
            context.family(EaForm).add(origin, kind, item)
        elif isinstance(item, type) and issubclass(item, OperandTable):
            (kind,) = get_args(item.model_fields["kind"].annotation)
            context.family(OperandTable).add(origin, kind, item)
        elif isinstance(item, type) and issubclass(item, Operand):
            for place in item.places:
                context.family(Operand).add(origin, (place, item.kind_name()), item)
        else:
            raise LoadError(f"{origin}: engine code contributes {item!r}, which no family takes")


def load_isa(spec_root: Path) -> IsaSpec:
    context, spec = _read(spec_root)
    _check(context, spec)
    return spec


def read_isa(spec_root: Path) -> IsaSpec:
    """The declarations with their references resolved, before the checks of load_isa: a declaration that only a
    check rejects (an encoding whose fields have the wrong widths) still reads.
    """
    return _read(spec_root)[1]


def _read(spec_root: Path) -> tuple[LoadContext, IsaSpec]:
    context = LoadContext(spec_root)
    base = _unit(context, "isa/base.yaml", "isa", None)
    extensions: Collection[Any, Unit] = Collection((), ())
    extensions.path, extensions.layout = "isa/extensions", EXTENSIONS
    if context.exists(EXTENSIONS.listing_file("isa")):
        for directory, relative in EXTENSIONS.members(context, "isa"):
            unit = _unit(context, relative, directory, extensions.path)
            extensions.add(unit, unit.identity)
    units = (base, *extensions)

    if base.depends or base.availability is not None:
        raise LoadError(f"{base.path}: the base has no depends and no availability")
    for unit in extensions:
        if unit.availability is None:
            raise LoadError(f"{unit.path}: an extension needs its availability bit in the CPUID extension directory")
    for unit in units:
        for dependency in unit.depends:
            dependency.resolve(context.registry)
            if not isinstance(dependency.get(), Unit) or dependency.get() is base:
                raise LoadError(f"{unit.path}: depends on {dependency.path}, which is not an extension")
    visible = _visible(base, units)
    context.visible = lambda origin: visible.get(origin, {origin})

    _contribute(context, base.path, importlib.import_module(BASE_MODULE).CONTRIBUTIONS)
    for unit in extensions:
        module = _engine(spec_root, unit)
        if module is not None:
            _contribute(context, unit.path, getattr(module, "CONTRIBUTIONS", ()))

    # Kind by kind across all units, so a kind can look up declarations of the kinds before it.
    kinds: list[tuple[str, Kind[Unit, Any]]] = [(origin, kind) for origin, _, kind in context.family(Kind).items()]
    for origin, kind in kinds:
        for unit in units:
            if origin in visible[unit.path]:
                content = kind.load(context, unit)
                if content is not None:
                    unit._contents[kind] = content
        apply_additions(context)

    resolve_all(context)
    spread_tbd(context.registry)
    rules = {str(name): rule for _, name, rule in context.family(WidthRule).items()}
    return context, IsaSpec(base, extensions, context.registry, rules)


def _check(context: LoadContext, spec: IsaSpec) -> None:
    check_value_tables(context)
    check_prose(context)
    check_collection(context, spec.extensions, ExtensionCollection, None, spec.extensions.path)
    for unit in spec.units:
        for kind, content in unit.contents():
            if isinstance(kind, CollectionKind):
                check_collection(context, content, kind.annotation, unit, content.path)
            else:
                check_keys(context, content, content.path, unit)
    for unit in spec.units:
        for kind, content in unit.contents():
            kind.check(context, unit, content)
    # Units add forms to each other's mnemonics and spellings can meet, so the encodings of a line are checked whole.
    check_ties(context.registry)
