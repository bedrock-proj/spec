"""Isa: the ISA specification, made of components: the base ISA `isa/` and its extensions."""

import importlib
import pathlib
import sys
from typing import ClassVar

from bedrock.control_register import ControlRegisters
from bedrock.cpuid import CpuidDirectory
from bedrock.declaration.tree.node import Node, Placeable
from bedrock.declaration.tree.node.collection import CollectionNode
from bedrock.declaration.tree.node.declaration import DeclarationNode
from bedrock.declaration.tree.node.group import GroupNode
from bedrock.declaration.unparsed import Unparsed
from bedrock.ea.profile import Profiles
from bedrock.event.directory import EventDirectory
from bedrock.instruction import Instructions
from bedrock.opcode_space import OpcodeSpace
from bedrock.page_table import PageTable
from bedrock.record.stack import StackRecords
from bedrock.record.state import StateRecords
from bedrock.register.group import RegisterGroups
from bedrock.size import Sizes
from bedrock.trigger_slot import TriggerSlot
from bedrock.value_table.condition_code import ConditionCodes
from bedrock.value_table.memory_order import MemoryOrders


class Component(Node):
    """A component of the ISA: the base ISA `isa/` or one extension. Every component holds these declarations."""

    contents: ClassVar[tuple[Placeable, ...]] = (
        RegisterGroups,
        ControlRegisters,
        CpuidDirectory,
        Profiles,
        EventDirectory,
        Instructions,
        StateRecords,
        StackRecords,
        ConditionCodes,
        MemoryOrders,
        OpcodeSpace,
        PageTable,
        Sizes,
        TriggerSlot,
    )


class Extension(Component, DeclarationNode[Unparsed]):
    """An extension. One that declares more than the base ISA has its own subclass in its entry module."""

    file_name = "extension.yaml"
    owns_contents = True


class Extensions(CollectionNode):
    directory_name = "extensions"
    list_file = "extension.yaml"
    element = Extension
    addressed = True

    def get_element_class(self, folder: pathlib.Path) -> type[Extension]:
        """`Extension`, or the subclass that the extension's entry module `bedrock.<extension>.extension` sets."""
        package = folder.name.lower()
        engine = folder / "engine"
        entry = engine / "bedrock" / package / "extension.py"
        if not entry.is_file():
            return Extension
        if str(engine) not in sys.path:
            sys.path.append(str(engine))
        extension = getattr(importlib.import_module(f"bedrock.{package}.extension"), "EXTENSION", None)
        if not (isinstance(extension, type) and issubclass(extension, Extension)):
            raise TypeError(f"{entry} must set EXTENSION to a subclass of Extension")
        return extension

    def get_element_base(self, target: DeclarationNode | None) -> Node | None:
        """The base ISA that holds the extensions, so that an extension's declarations can add to its declarations."""
        return self.parent


class Isa(Component, GroupNode):
    directory_name = "isa"
    owns_contents = True
    contents = (Extensions,)
