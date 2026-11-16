"""Loading registers: registers/formats/ holds shared formats, registers/register.yaml lists group directories."""

from __future__ import annotations

from dataclasses import dataclass

from bedrock.collection import Collection
from bedrock.errors import LoadError
from bedrock.format import Format
from bedrock.key.name import Name
from bedrock.key.number import Number
from bedrock.loader.array import expand_member
from bedrock.loader.context import LoadContext
from bedrock.loader.field_tables import check_field_tables, load_field_tables
from bedrock.loader.kind import Kind
from bedrock.loader.listing import read_listing
from bedrock.register import Register
from bedrock.register.group import GroupAugment, RegisterGroup
from bedrock.unit import Unit


@dataclass
class RegisterContent:
    formats: Collection[Name, Format]
    groups: Collection[Name, RegisterGroup]
    augments: tuple[GroupAugment, ...]


class RegisterKind(Kind[Unit]):
    slot = "registers"

    def load(self, context: LoadContext, unit: Unit) -> RegisterContent | None:
        listing = f"{unit.root}/registers/register.yaml"
        if not context.exists(listing):
            return None
        formats = self._formats(context, unit)
        groups: list[RegisterGroup] = []
        augments: list[GroupAugment] = []
        for element in read_listing(context.read(listing), listing):
            directory = f"{unit.root}/registers/{element}"
            relative = f"{directory}/group.yaml"
            if not context.exists(relative):
                raise LoadError(f"{listing}: {relative} for group {element} does not exist")
            data = context.read(relative)
            model = GroupAugment if isinstance(data, dict) and "augments" in data else RegisterGroup
            group = context.validate(model, data, relative)
            context.registry.add(group, f"{unit.path}/registers/{group.name}")
            group._members = self._members(context, directory, group.path)
            (augments if isinstance(group, GroupAugment) else groups).append(group)
        return RegisterContent(
            Collection(tuple(formats), tuple(item.name for item in formats)),
            Collection(tuple(groups), tuple(group.name for group in groups)),
            tuple(augments),
        )

    def _formats(self, context: LoadContext, unit: Unit) -> list[Format]:
        listing = f"{unit.root}/registers/formats/format.yaml"
        if not context.exists(listing):
            return []
        formats: list[Format] = []
        for element in read_listing(context.read(listing), listing):
            relative = f"{unit.root}/registers/formats/{element}/format.yaml"
            if not context.exists(relative):
                raise LoadError(f"{listing}: {relative} for member {element} does not exist")
            item = context.validate(Format, context.read(relative), relative)
            context.registry.add(item, f"{unit.path}/registers/formats/{item.name}")
            for field in item.fields:
                context.registry.add(field, f"{item.path}#{field.name}")
            load_field_tables(context, item, f"{unit.root}/registers/formats/{element}", relative)
            formats.append(item)
        return formats

    def _members(self, context: LoadContext, directory: str, path: str) -> list[Register]:
        listing = f"{directory}/register.yaml"
        if not context.exists(listing):
            raise LoadError(f"{listing}: a register group needs its listing")
        members: list[Register] = []
        for element in read_listing(context.read(listing), listing):
            relative = f"{directory}/{element}/register.yaml"
            if not context.exists(relative):
                raise LoadError(f"{listing}: {relative} for member {element} does not exist")
            for data in expand_member(context.read(relative), relative):
                register = context.validate(Register, data, relative)
                context.registry.add(register, f"{path}/{register.name}")
                for field in register.fields:
                    context.registry.add(field, f"{register.path}#{field.name}")
                load_field_tables(context, register, f"{directory}/{element}", relative)
                members.append(register)
        return members

    def check(self, context: LoadContext, unit: Unit, content: RegisterContent) -> None:
        for item in content.formats:
            context.spaces["Format"].add(Name(item.name), item.path)
            check_field_tables(item, item.path)
        for added in content.augments:
            added.augments.get()._members.extend(added.members)
        for group in content.groups:
            context.spaces["RegisterGroup"].add(Name(group.name), group.path)
            if isinstance(group.width, str) and group.width not in unit.width_rules:
                raise LoadError(f"{group.path}: no width rule {group.width} for {unit.name} or the units it depends on")
        holders = [(group, group.members) for group in content.groups]
        holders += [(added.augments.get(), added.members) for added in content.augments]
        for group, members in holders:
            for register in members:
                context.spaces["Register"].add(Name(register.name), register.path)
                self._check_against_group(group, register)
                check_field_tables(register, register.path)
                if register.encoding is not None:
                    context.spaces[f"Encoding[{group.path}]"].add(
                        Number(register.encoding, register.encoding), register.path
                    )

    @staticmethod
    def _check_against_group(group: RegisterGroup, register: Register) -> None:
        if not group.encoded and register.encoding is not None:
            raise LoadError(f"{register.path}: {group.path} is not encoded, so its registers take no encoding")
        layout = register.bit_layout.layout
        if layout is not None:
            if not isinstance(group.width, int):
                raise LoadError(
                    f"{register.path}: {group.path} has width rule {group.width}, so its registers take no layout"
                )
            if layout.width != group.width:
                raise LoadError(
                    f"{register.path}: layout is {layout.width} bits; {group.path} registers are {group.width}"
                )


KIND = RegisterKind()
