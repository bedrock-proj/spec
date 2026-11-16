from __future__ import annotations

from bedrock.collection import Collection
from bedrock.constraint_reason import ConstraintReason
from bedrock.entity import Entity
from bedrock.key.name import Name
from bedrock.key.scope import CollectionScope


class ConstraintReasonTable(Entity):
    """A unit's constraint_reason.yaml. A reason is named by its map key."""

    reasons: Collection[Name[CollectionScope], ConstraintReason]
