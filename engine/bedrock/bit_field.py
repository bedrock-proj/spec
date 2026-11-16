from __future__ import annotations

from typing import Any

from bedrock.entity import Entity
from bedrock.ref import Ref
from bedrock.value_table import ValueTable


class BitField(Entity):
    """A named bit range of a layout. The layout's letter selects its bits; path is <owner path>#<name>.

    values names the table of this field's named values, if the field has one.
    """

    description: str
    values: Ref[ValueTable[Any]] | None = None
