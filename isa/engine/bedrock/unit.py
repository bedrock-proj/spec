from __future__ import annotations

from typing import Any

from pydantic import PrivateAttr

from bedrock.cpuid.extension_bit import ExtensionBit
from bedrock.entity import Entity
from bedrock.ref import Ref
from bedrock.register.width import WidthRule


class Unit(Entity):
    """The base ISA or one extension. Each kind puts its content in its own slot."""

    description: str | None = None
    depends: list[Ref[Unit]] = []
    cpuid: ExtensionBit | None = None

    _root: str = PrivateAttr(default="")
    _contents: dict[str, object] = PrivateAttr(default_factory=dict)
    _width_rules: dict[str, WidthRule] = PrivateAttr(default_factory=dict)
    _ea_form_kinds: dict[str, Any] = PrivateAttr(default_factory=dict)
    _value_tables: dict[str, Any] = PrivateAttr(default_factory=dict)

    @property
    def root(self) -> str:
        """The directory of this unit's files (isa for the base)."""
        return self._root

    @property
    def width_rules(self) -> dict[str, WidthRule]:
        """Register width rules of this unit, the base and the units it depends on."""
        return self._width_rules

    @property
    def ea_form_kinds(self) -> dict[str, Any]:
        """EA form kinds of this unit, the base and the units it depends on."""
        return self._ea_form_kinds

    @property
    def value_tables(self) -> dict[str, Any]:
        """Operand tables this unit's own engine code defines: file name to table type."""
        return self._value_tables

    def content(self, slot: str) -> object | None:
        return self._contents.get(slot)
