from __future__ import annotations

from bedrock.loader.kind import DeclarationKind
from bedrock.opcode_space.table import OpcodeSpaceTable
from bedrock.unit import Unit

OPCODE_SPACE = DeclarationKind[Unit, OpcodeSpaceTable]("opcode_space", "opcode_space.yaml", OpcodeSpaceTable)
