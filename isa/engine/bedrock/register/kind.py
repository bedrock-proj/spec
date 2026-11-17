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


class FormatKind(CollectionKind[Unit, Format]):
    def check(self, context: LoadContext, unit: Unit, formats: Collection[Any, Format]) -> None:
        for item in formats:
            item.check_values()


class RegisterKind(CollectionKind[Unit, RegisterGroup]):
    def check(self, context: LoadContext, unit: Unit, groups: Collection[Any, RegisterGroup]) -> None:
        rules = context.visible_members(WidthRule, unit.path)
        for group in groups:
            if isinstance(group.width, str) and group.width not in rules:
                raise LoadError(f"{group.path}: no width rule {group.width} for {unit.name} or the units it depends on")
            for register in group.members:
                if not group.encoded and register.encoding is not None:
                    raise LoadError(f"{register.path}: {group.path} is not encoded, so its registers take no encoding")
                layout = register.bit_layout.layout
                if layout is not None and not isinstance(group.width, int):
                    raise LoadError(
                        f"{register.path}: {group.path} has width rule {group.width}, so its registers take no layout"
                    )
                if layout is not None and layout.width != group.width:
                    raise LoadError(
                        f"{register.path}: layout is {layout.width} bits; {group.path} registers are {group.width}"
                    )
                register.check_values()
                if (
                    register.availability is not None
                    and register.availability.get().kind is not CpuidFieldKind.PREDICATE
                ):
                    raise LoadError(
                        f"{register.path}: availability {register.availability.path} is not a CPUID predicate"
                    )


REGISTER_FORMATS = FormatKind(
    "registers/formats",
    DirectoryLayout("registers/formats", "format", "format"),
    Collection[Name[FormatName], Format],
)
REGISTERS = RegisterKind(
    "registers",
    DirectoryLayout("registers", "register", "group"),
    Collection[Name[RegisterGroupName], RegisterGroup],
)
