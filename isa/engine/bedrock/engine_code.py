"""What a unit's engine code adds to the loader: width rules, EA form kinds and operand tables."""

from __future__ import annotations

from dataclasses import dataclass, field
from types import ModuleType
from typing import Any

from bedrock.register.width import WidthRule


@dataclass(frozen=True)
class EngineCode:
    """ea_form_kinds maps a form kind to its type; value_tables maps a table file name to its table type."""

    width_rules: tuple[WidthRule, ...] = ()
    ea_form_kinds: dict[str, Any] = field(default_factory=dict)
    value_tables: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def of(cls, module: ModuleType) -> EngineCode:
        return cls(
            tuple(getattr(module, "WIDTH_RULES", ())),
            dict(getattr(module, "EA_FORM_KINDS", {})),
            dict(getattr(module, "VALUE_TABLES", {})),
        )
