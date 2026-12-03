from __future__ import annotations

from bedrock.entity import Entity
from bedrock.value_table.row import ValueRow


class TableValue(Entity, ValueRow):
    """One named value. Its path is <table path>#<name>."""

    description: str
