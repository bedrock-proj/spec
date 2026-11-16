from __future__ import annotations

from bedrock.collection import Collection
from bedrock.entity import Entity
from bedrock.key.name import Name
from bedrock.key.scope import CollectionScope
from bedrock.opcode_space import OpcodeSpace


class OpcodeSpaceTable(Entity):
    """isa/opcode_space.yaml. A space is named by its map key."""

    spaces: Collection[Name[CollectionScope], OpcodeSpace]
