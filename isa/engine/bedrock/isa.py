from __future__ import annotations

import importlib
import sys
from dataclasses import dataclass
from pathlib import Path

from bedrock.collection import Collection
from bedrock.ea.form import FORM_KINDS
from bedrock.engine_code import EngineCode
from bedrock.errors import LoadError
from bedrock.key.name import Name
from bedrock.key.number import Number
from bedrock.loader.context import LoadContext
from bedrock.loader.kind import Kind, load_kind
from bedrock.loader.listing import read_listing
from bedrock.loader.references import iter_refs, resolve_all
from bedrock.loader.registry import Registry
from bedrock.operand_table import BASE_TABLES
from bedrock.spec import Spec
from bedrock.unit import Unit

# Kind modules of the base. An extension registers its own new kinds in its extension module.
BASE_KINDS = (
    "bedrock.size",
    "bedrock.register.kind",
    "bedrock.control_register.kind",
    "bedrock.cpuid.kind",
    "bedrock.operand_table",
    "bedrock.ea.kind",
    "bedrock.instruction.instruction",
)

# Engine code of the base: the EA form kinds and operand tables it defines.
BASE_ENGINE = EngineCode(ea_form_kinds=FORM_KINDS, value_tables=BASE_TABLES)

# An extension's engine code is isa/extensions/<name>/engine/bedrock/<name>/, entered through extension.py.
EXTENSION_MODULE = "bedrock.{name}.extension"


@dataclass
class IsaSpec(Spec):
    base: Unit
    extensions: Collection[Name, Unit]
    registry: Registry

    @property
    def units(self) -> tuple[Unit, ...]:
        return (self.base, *self.extensions)


def _load_unit(context: LoadContext, relative: str, root: str, collection: str | None) -> Unit:
    """The base has path isa; an extension has path isa/extensions/<name>. root is the unit's directory."""
    unit = context.validate(Unit, context.read(relative) or {}, relative)
    context.registry.add(unit, "isa" if collection is None else f"{collection}/{unit.name}")
    unit._root = root
    return unit


def _owner(path: str, units: tuple[Unit, ...]) -> Unit:
    """The unit whose path is the longest prefix of the path."""
    owners = [unit for unit in units if path == unit.path or path.startswith(unit.path + "/")]
    return max(owners, key=lambda unit: len(unit.path))


def _visible(unit: Unit, base: Unit) -> set[str]:
    """Paths of the units a unit may point into: itself, the base and its dependencies, transitively."""
    seen = {unit.path, base.path}
    pending = [unit]
    while pending:
        for dependency in pending.pop().depends:
            target = dependency.get()
            if target.path not in seen:
                seen.add(target.path)
                pending.append(target)
    return seen


def _check_visibility(registry: Registry, base: Unit, extensions: list[Unit]) -> None:
    units = (base, *extensions)
    for entity in registry:
        owner = _owner(entity.path, units)
        visible = _visible(owner, base)
        for ref in iter_refs(entity):
            target = _owner(ref.path, units)
            if target.path not in visible:
                raise LoadError(
                    f"{entity.path}: {ref.path} belongs to {target.name}, which {owner.name} does not depend on"
                )


def _extension_engine(spec_root: Path, unit: Unit) -> EngineCode:
    """An extension's engine code; empty when it has no engine directory."""
    engine = spec_root / unit.root / "engine"
    if not engine.is_dir():
        return EngineCode()
    if str(engine) not in sys.path:
        sys.path.append(str(engine))
    return EngineCode.of(importlib.import_module(EXTENSION_MODULE.format(name=unit.root.rsplit("/", 1)[1])))


def _assign_engine_code(units: tuple[Unit, ...], own: dict[str, EngineCode]) -> None:
    """A unit reads its own operand tables and sees the width rules and EA form kinds of itself and its dependencies."""
    for label, pick in (
        ("width rule", lambda code: [rule.name for rule in code.width_rules]),
        ("EA form kind", lambda code: list(code.ea_form_kinds)),
    ):
        defined: dict[str, str] = {}
        for owner_path, code in own.items():
            for name in pick(code):
                if name in defined:
                    raise LoadError(f"{owner_path}: {label} {name} is also defined by {defined[name]}")
                defined[name] = owner_path
    for unit in units:
        unit._value_tables = own.get(unit.path, EngineCode()).value_tables
        for path in sorted(_visible(unit, units[0])):
            code = own.get(path, EngineCode())
            unit._width_rules.update((rule.name, rule) for rule in code.width_rules)
            unit._ea_form_kinds.update(code.ea_form_kinds)


def load_isa(spec_root: Path) -> IsaSpec:
    context = LoadContext(spec_root)
    base = _load_unit(context, "isa/base.yaml", "isa", None)

    extensions: list[Unit] = []
    listing = "isa/extensions/extension.yaml"
    if context.exists(listing):
        for element in read_listing(context.read(listing), listing):
            root = f"isa/extensions/{element}"
            relative = f"{root}/extension.yaml"
            if not context.exists(relative):
                raise LoadError(f"{listing}: {relative} for member {element} does not exist")
            extensions.append(_load_unit(context, relative, root, "isa/extensions"))
    units = (base, *extensions)

    if base.depends or base.cpuid is not None:
        raise LoadError(f"{base.path}: the base has no depends and no cpuid")
    for unit in extensions:
        if unit.cpuid is None:
            raise LoadError(f"{unit.path}: an extension needs its cpuid bit in the extension directory")
        context.spaces["ExtensionLeaf"].add(Number(unit.cpuid.leaf, unit.cpuid.leaf), unit.path)

    for unit in units:
        for dependency in unit.depends:
            dependency.resolve(context.registry)
            if not isinstance(dependency.get(), Unit) or dependency.get() is base:
                raise LoadError(f"{unit.path}: depends on {dependency.path}, which is not an extension")
    own = {base.path: BASE_ENGINE}
    own.update((unit.path, _extension_engine(spec_root, unit)) for unit in extensions)
    _assign_engine_code(units, own)

    # Kind by kind across all units, so a kind can look up declarations of the kinds before it.
    kinds: list[Kind[Unit]] = [load_kind(module) for module in BASE_KINDS]
    for kind in kinds:
        for unit in units:
            content = kind.load(context, unit)
            if content is not None:
                unit._contents[kind.slot] = content

    resolve_all(context.registry)
    _check_visibility(context.registry, base, extensions)

    for unit in units:
        for kind in kinds:
            content = unit.content(kind.slot)
            if content is not None:
                kind.check(context, unit, content)

    return IsaSpec(base, Collection(tuple(extensions), tuple(unit.name for unit in extensions)), context.registry)
