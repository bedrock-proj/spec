"""Loading control registers: control_registers/control_register.yaml lists them."""

from __future__ import annotations

from bedrock.collection import Collection
from bedrock.control_register import WIDTH, ControlRegister
from bedrock.errors import LoadError
from bedrock.key.name import Name
from bedrock.key.number import Number
from bedrock.loader.array import expand_member
from bedrock.loader.context import LoadContext
from bedrock.loader.field_tables import check_field_tables, load_field_tables
from bedrock.loader.kind import Kind
from bedrock.loader.listing import read_listing
from bedrock.unit import Unit


class ControlRegisterKind(Kind[Unit]):
    slot = "control_registers"

    def load(self, context: LoadContext, unit: Unit) -> Collection[Name, ControlRegister] | None:
        listing = f"{unit.root}/control_registers/control_register.yaml"
        if not context.exists(listing):
            return None
        members: list[ControlRegister] = []
        for element in read_listing(context.read(listing), listing):
            relative = f"{unit.root}/control_registers/{element}/control_register.yaml"
            if not context.exists(relative):
                raise LoadError(f"{listing}: {relative} for member {element} does not exist")
            for data in expand_member(context.read(relative), relative):
                register = context.validate(ControlRegister, data, relative)
                context.registry.add(register, f"{unit.path}/control_registers/{register.name}")
                for field in register.fields:
                    context.registry.add(field, f"{register.path}#{field.name}")
                load_field_tables(context, register, f"{unit.root}/control_registers/{element}", relative)
                members.append(register)
        return Collection(tuple(members), tuple(member.name for member in members))

    def check(self, context: LoadContext, unit: Unit, registers: Collection[Name, ControlRegister]) -> None:
        for register in registers:
            context.spaces["Register"].add(Name(register.name), register.path)
            context.spaces["ControlSelector"].add(Number(register.selector, register.selector), register.path)
            layout = register.bit_layout.layout
            if layout is not None and layout.width != WIDTH:
                raise LoadError(f"{register.path}: layout is {layout.width} bits; control registers are {WIDTH}")
            check_field_tables(register, register.path)


KIND = ControlRegisterKind()
