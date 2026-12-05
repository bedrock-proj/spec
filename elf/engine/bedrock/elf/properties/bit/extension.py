"""A program property bit that names an ISA extension."""

from __future__ import annotations

from bedrock.declaration.reference import Ref
from bedrock.elf.properties.bit import Bit
from bedrock.unit import Unit


class ExtensionBit(Bit):
    """A bit that names an ISA extension."""

    extension: Ref[Unit]
