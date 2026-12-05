"""Base ISA `Instruction` aggregate root declaration (D5)."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from pydantic import Field, field_validator

from bedrock.cpuid.field.predicate import PredicateField
from bedrock.declaration.entity import Entity
from bedrock.declaration.error import LoadError
from bedrock.declaration.key import KeySpace, Pattern
from bedrock.declaration.reference import Ref
from bedrock.declaration.specification import Spec
from bedrock.declaration.tex_text import TexText
from bedrock.instruction.flags import FlagsEffect
from bedrock.instruction.form import InstructionForm, parse_implicit_map
from bedrock.instruction.implicit import ImplicitAccess
from bedrock.instruction.implicit.memory import ImplicitMemory
from bedrock.instruction.privilege import Privilege
from bedrock.instruction.repeat import Repeat
from bedrock.instruction.syntax import MnemonicAlias
from bedrock.opcode_space import OpcodeSpace
from bedrock.register import Register


class Instruction(Entity):
    """Architectural instruction specification (`instructions/<name>/instruction.yaml`, D5)."""

    title: TexText = Field(min_length=1)
    prose: tuple[str, ...] = ()
    privilege: Privilege
    repeat: Repeat | None = None
    aliases: tuple[MnemonicAlias, ...] = ()
    flags: FlagsEffect
    implicit: dict[str, ImplicitAccess] = Field(default_factory=dict)
    operands: dict[str, TexText] = Field(default_factory=dict)
    operand_tables: tuple[str, ...] = ()
    required_cpuid: tuple[Ref[PredicateField], ...] = ()
    forms: tuple[InstructionForm, ...] = Field(min_length=1)

    @field_validator("implicit", mode="before")
    @classmethod
    def _parse_implicit(cls, raw: object) -> dict[str, ImplicitAccess]:
        return parse_implicit_map(raw)

    @property
    def is_architectural_name(self) -> bool:
        return True

    def role_of(self, operand: Any) -> TexText | None:
        """Return reader-facing role description declared for `operand`, if any."""
        name = getattr(operand, "name", operand)
        return self.operands.get(str(name))

    def shared_requirements(self, unit: Any) -> tuple[PredicateField, ...]:
        """CPUID predicates shared identically across every form of this instruction."""
        by_paths = {}
        for form in self.forms:
            reqs = form.all_required_cpuid(unit, self.required_cpuid)
            by_paths[tuple(pred.path for pred in reqs)] = reqs
        return next(iter(by_paths.values())) if len(by_paths) == 1 else ()

    def check(
        self,
        opcode_space: OpcodeSpace,
        flags_register: Register,
        spec: Spec,
        *,
        key_spaces: Mapping[Any, KeySpace[Pattern]] | None = None,
    ) -> None:
        """Validate condition flags, implicit memory addresses, and every encoding form."""
        where = str(self.path)
        self.flags.check_against_register(flags_register, self.operands, f"{where}.flags")
        for imp_name, imp in self.implicit.items():
            if isinstance(imp, ImplicitMemory) and imp.address not in self.operands:
                raise LoadError(f"{where}.implicit.{imp_name}: address {imp.address!r} not in operands")
        for idx, form in enumerate(self.forms):
            form.check(
                self.path,
                idx,
                self.operands,
                opcode_space,
                spec,
                key_spaces=key_spaces,
            )
            form_ops = form.operands_by_name
            for imp_name, imp in form.implicit.items():
                if isinstance(imp, ImplicitMemory) and imp.address not in form_ops:
                    raise LoadError(f"{where}.forms[{idx}].implicit.{imp_name}: address {imp.address!r} missing")
