"""Contract for ISA extension packages (`bedrock.<ext>.extension`, D4, U-033, U-054)."""

from __future__ import annotations

import importlib
import sys
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from pathlib import Path as FsPath
from typing import Any

from pydantic import BaseModel

from bedrock.declaration.entity import Entity
from bedrock.declaration.error import LoadError
from bedrock.declaration.kind import Kind
from bedrock.declaration.specification import Spec
from bedrock.ea.form import Form as EaForm
from bedrock.ea.update import UpdateRule
from bedrock.instruction.operand import Operand
from bedrock.register.width import WidthRule
from bedrock.unit import Unit
from bedrock.value_table import ValueTable


@dataclass(frozen=True)
class ExtraKind:
    """Extension-owned standalone declaration kind under its unit directory (U-054)."""

    kind: Kind[Any]
    register_members: Callable[[Any, Spec], None] | None = None
    check: Callable[[Any, Spec], None] | None = None


@dataclass(frozen=True)
class ExtensionContract:
    """Schema extensions and extra declarations exported as `EXTENSION` by `bedrock.<ext>.extension`."""

    mixins: Mapping[type[Entity], type[BaseModel]] = field(default_factory=dict)
    operand_kinds: Mapping[str, type[Operand]] = field(default_factory=dict)
    fixed_kinds: Mapping[str, type[Operand]] = field(default_factory=dict)
    ea_form_kinds: Mapping[str, type[EaForm]] = field(default_factory=dict)
    table_kinds: Mapping[str, type[ValueTable[Any]]] = field(default_factory=dict)
    ea_update_rules: Mapping[str, UpdateRule] = field(default_factory=dict)
    width_rules: Mapping[str, WidthRule] = field(default_factory=dict)
    extra_kinds: tuple[ExtraKind, ...] = ()
    checks: tuple[Callable[[Spec], None], ...] = ()


def load_extension_contract(unit: Unit, root: FsPath) -> ExtensionContract | None:
    """Import `EXTENSION` from `bedrock.<ext>.extension` if its `extension.py` exists (D4)."""
    package = unit.package_name
    engine_dir = root / unit.root_dir / "engine"
    entry_file = engine_dir / "bedrock" / package / "extension.py"
    if not entry_file.is_file():
        return None
    engine_str = str(engine_dir)
    if engine_str not in sys.path:
        sys.path.insert(0, engine_str)
    module_name = f"bedrock.{package}.extension"
    module = importlib.import_module(module_name)
    contract = getattr(module, "EXTENSION", None)
    if not isinstance(contract, ExtensionContract):
        raise LoadError(
            f"extension module {module_name!r} must export EXTENSION: ExtensionContract",
            file=entry_file.as_posix(),
        )
    return contract
