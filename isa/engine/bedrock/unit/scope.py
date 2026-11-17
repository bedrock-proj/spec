"""Key scopes that collections of several units share."""

from __future__ import annotations

from bedrock.key.scope.shared import SharedScope


class RegisterName(SharedScope):
    """Register and control register names."""


class ControlSelector(SharedScope):
    pass


class SizeName(SharedScope):
    pass


class SizeSetName(SharedScope):
    pass


class FormatName(SharedScope):
    pass


class RegisterGroupName(SharedScope):
    pass


class EaProfileName(SharedScope):
    pass


class Mnemonic(SharedScope):
    pass


class OpcodePattern(SharedScope):
    """Encodings of one opcode space; the owner is the opcode space path."""


class EaCompactPattern(SharedScope):
    """Compact encodings of one EA profile; the owner is the profile path."""


class EaDescriptorPattern(SharedScope):
    """Extended descriptors of one EA profile; the owner is the profile path."""


class EventName(SharedScope):
    """Event names of every class and unit."""
