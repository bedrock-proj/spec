"""Register kinds: registers/formats/ holds shared formats, registers/register.yaml lists the group directories."""

from __future__ import annotations

from typing import Any

from bedrock.collection import Collection
from bedrock.collection.layout.directory import DirectoryLayout
from bedrock.cpuid.field import CpuidFieldKind
from bedrock.errors import LoadError
from bedrock.format import Format
from bedrock.key.name import Name
from bedrock.loader.context import LoadContext
from bedrock.loader.kind import CollectionKind
from bedrock.register.group import RegisterGroup
from bedrock.register.width import WidthRule
from bedrock.unit import Unit
from bedrock.unit.scope import FormatName, RegisterGroupName


class RegisterKind(CollectionKind[Unit, RegisterGroup]):
    def load(self, context: LoadContext, owner: Unit) -> Collection[Any, RegisterGroup] | None:
        """The groups, each with the width rule that its width names among the rules its unit sees."""
        groups = super().load(context, owner)
        if groups is None:
            return None
        for group in groups:
            if group.bits is None:
                group.use_rule(
                    context.member(WidthRule, group.width, owner.path, f"{group.path}: {owner.name} width rule")
                )
        return groups

    def check(self, context: LoadContext, unit: Unit, groups: Collection[Any, RegisterGroup]) -> None:
        for group in groups:
            if group.rule is not None:
                # The values a width rule reads come from declarations (a CPUID field), so they are there to read.
                group.rule.values(context.registry)
            if group.encoded and not any(register.encoding is not None for register in group.members):
                raise LoadError(f"{group.path} is encoded, so a register of it takes an encoding")
            for register in group.members:
                if not group.encoded and register.encoding is not None:
                    raise LoadError(f"{register.path}: {group.path} is not encoded, so its registers take no encoding")
                layout = register.bit_layout.layout
                if layout is not None and group.rule is not None:
                    raise LoadError(
                        f"{register.path}: {group.path} has width rule {group.width}, so its registers take no layout"
                    )
                if layout is not None and layout.width != group.bits:
                    raise LoadError(
                        f"{register.path}: layout is {layout.width} bits; {group.path} registers are {group.width}"
                    )
                if (
                    register.availability is not None
                    and register.availability.get().kind is not CpuidFieldKind.PREDICATE
                ):
                    raise LoadError(
                        f"{register.path}: availability {register.availability.path} is not a CPUID predicate"
                    )


REGISTER_FORMATS = CollectionKind[Unit, Format](
    "registers/formats",
    DirectoryLayout("registers/formats", "format", "format"),
    Collection[Name[FormatName], Format],
)
REGISTERS = RegisterKind(
    "registers",
    DirectoryLayout("registers", "register", "group"),
    Collection[Name[RegisterGroupName], RegisterGroup],
)
