"""Control registers: control_registers/control_register.yaml lists them."""

from __future__ import annotations

from typing import Any

from bedrock.collection import Collection
from bedrock.collection.layout.directory import DirectoryLayout
from bedrock.control_register import ControlRegister, SelectorWidth
from bedrock.errors import LoadError
from bedrock.key.keys import Keys
from bedrock.key.name import Name
from bedrock.key.number import Number
from bedrock.loader.context import LoadContext
from bedrock.loader.kind import CollectionKind
from bedrock.unit import Unit
from bedrock.unit.scope import ControlSelector, RegisterName


class ControlRegisterKind(CollectionKind[Unit, ControlRegister]):
    def check(self, context: LoadContext, unit: Unit, registers: Collection[Any, ControlRegister]) -> None:
        for register in registers:
            layout = register.bit_layout.layout
            if layout is not None and layout.width != register.layout_bits:
                raise LoadError(
                    f"{register.path}: layout is {layout.width} bits; control registers are {register.layout_bits}"
                )
            register.check_values()


CONTROL_REGISTERS = ControlRegisterKind(
    "control_registers",
    DirectoryLayout("control_registers", "control_register", "control_register"),
    Collection[Keys[Name[RegisterName], Number[SelectorWidth, ControlSelector]], ControlRegister],
)
