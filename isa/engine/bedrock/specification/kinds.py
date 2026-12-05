"""Per-`Unit` schema assembly composing base models with dependency extension mixins (D4)."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from pydantic import BaseModel

from bedrock.control_register import ControlRegister
from bedrock.declaration.entity import Entity
from bedrock.declaration.path import Path
from bedrock.declaration.specification import compose_model
from bedrock.ea.form import Form as EaForm
from bedrock.ea.form.compact.escape import EscapeForm
from bedrock.ea.form.compact.immediate import ImmediateForm
from bedrock.ea.form.compact.memory import MemoryForm
from bedrock.ea.form.extended import ExtendedForm
from bedrock.ea.profile import Profile
from bedrock.ea.update import UpdateRule
from bedrock.ea.update.one import OneUpdate
from bedrock.ea.update.scale import ScaleUpdate
from bedrock.event import Event
from bedrock.event.classes import EventClass
from bedrock.event.frame import Frame
from bedrock.instruction import Instruction
from bedrock.instruction.form import BASE_FIXED_KINDS, BASE_OPERAND_KINDS
from bedrock.instruction.operand import Operand
from bedrock.register import Register
from bedrock.register.group import RegisterGroup
from bedrock.register.width import WidthRule
from bedrock.size import Size
from bedrock.specification.extension import ExtensionContract, ExtraKind
from bedrock.unit import Unit
from bedrock.value_table import ValueTable

BASE_EA_FORM_KINDS: Mapping[str, type[EaForm]] = {
    "memory": MemoryForm,
    "escape": EscapeForm,
    "immediate": ImmediateForm,
    "extended": ExtendedForm,
}

BASE_EA_UPDATE_RULES: Mapping[str, UpdateRule] = {
    "scale": ScaleUpdate(),
    "one": OneUpdate(),
}


def _collect_mixins[E: Entity](
    base: type[E],
    contracts: Sequence[ExtensionContract],
) -> type[E]:
    mixins: list[type[BaseModel]] = []
    for contract in contracts:
        mixin = contract.mixins.get(base)
        if mixin is not None:
            mixins.append(mixin)
    return compose_model(base, mixins)


@dataclass(frozen=True)
class UnitKinds:
    """Composed declaration model types and dispatch registries valid for one `Unit`."""

    size: type[Size]
    register: type[Register]
    register_group: type[RegisterGroup]
    control_register: type[ControlRegister]
    event: type[Event]
    event_class: type[EventClass]
    frame: type[Frame]
    instruction: type[Instruction]
    profile: type[Profile]
    ea_form_kinds: Mapping[str, type[EaForm]]
    operand_kinds: Mapping[str, type[Operand]]
    fixed_kinds: Mapping[str, type[Operand]]
    table_kinds: Mapping[str, type[ValueTable[Any]]]
    width_rules: Mapping[str, WidthRule]
    ea_update_rules: Mapping[str, UpdateRule]
    extra_kinds: tuple[ExtraKind, ...]

    def validation_context(self) -> dict[str, object]:
        """Return the Pydantic `ValidationInfo.context` dict carrying unit registries."""
        return {
            "operand_kinds": self.operand_kinds,
            "fixed_kinds": self.fixed_kinds,
            "ea_form_kinds": self.ea_form_kinds,
            "update_rules": self.ea_update_rules,
            "width_rules": self.width_rules,
        }


def assemble_unit_kinds(
    unit: Unit,
    ordered_units: Sequence[Unit],
    contracts: Mapping[Path, ExtensionContract],
) -> UnitKinds:
    """Assemble `UnitKinds` for `unit` from its transitive `depends` chain in topological order."""
    dep_paths = {dep.path for dep in unit.dependencies()} | {unit.path}
    chain = [contracts[u.path] for u in ordered_units if u.path in dep_paths and u.path in contracts]

    operand_kinds: dict[str, type[Operand]] = dict(BASE_OPERAND_KINDS)
    fixed_kinds: dict[str, type[Operand]] = dict(BASE_FIXED_KINDS)
    ea_form_kinds: dict[str, type[EaForm]] = dict(BASE_EA_FORM_KINDS)
    table_kinds: dict[str, type[ValueTable[Any]]] = {}
    ea_update_rules: dict[str, UpdateRule] = dict(BASE_EA_UPDATE_RULES)
    width_rules: dict[str, WidthRule] = {}

    for contract in chain:
        operand_kinds.update(contract.operand_kinds)
        fixed_kinds.update(contract.fixed_kinds)
        ea_form_kinds.update(contract.ea_form_kinds)
        table_kinds.update(contract.table_kinds)
        ea_update_rules.update(contract.ea_update_rules)
        width_rules.update(contract.width_rules)

    base_group = _collect_mixins(RegisterGroup, chain)
    bound_group = base_group.with_width_rules(width_rules) if width_rules else base_group

    base_profile = _collect_mixins(Profile, chain)
    bound_profile = base_profile.with_update_rules(ea_update_rules)

    own_contract = contracts.get(unit.path)
    extra_kinds = own_contract.extra_kinds if own_contract is not None else ()

    return UnitKinds(
        size=_collect_mixins(Size, chain),
        register=_collect_mixins(Register, chain),
        register_group=bound_group,
        control_register=_collect_mixins(ControlRegister, chain),
        event=_collect_mixins(Event, chain),
        event_class=_collect_mixins(EventClass, chain),
        frame=_collect_mixins(Frame, chain),
        instruction=_collect_mixins(Instruction, chain),
        profile=bound_profile,
        ea_form_kinds=ea_form_kinds,
        operand_kinds=operand_kinds,
        fixed_kinds=fixed_kinds,
        table_kinds=table_kinds,
        width_rules=width_rules,
        ea_update_rules=ea_update_rules,
        extra_kinds=extra_kinds,
    )
