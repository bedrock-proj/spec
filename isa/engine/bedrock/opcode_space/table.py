from __future__ import annotations

from bedrock.collection import Collection
from bedrock.entity import Entity
from bedrock.event import Event
from bedrock.key.name import Name
from bedrock.key.scope import CollectionScope
from bedrock.opcode_space import OpcodeSpace
from bedrock.ref import Ref


class OpcodeSpaceTable(Entity):
    """isa/opcode_space.yaml. A space is named by its map key.

    The events decode raises (U-167): default_event for a bit string no encoding matches, reserved_value_event for
    a field value outside the values its operand allows or field values whose sum a form forbids, unavailable_event
    when a CPUID bit the form requires is off, operand_relation_event when operands an overlap forbids name the same
    state (U-116).
    """

    spaces: Collection[Name[CollectionScope], OpcodeSpace]
    default_event: Ref[Event]
    reserved_value_event: Ref[Event]
    unavailable_event: Ref[Event]
    operand_relation_event: Ref[Event]
