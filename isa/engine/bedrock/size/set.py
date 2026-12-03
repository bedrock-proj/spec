from __future__ import annotations

from typing import Any

from bedrock.collection import NamedByKeyMixin
from bedrock.ref import Ref
from bedrock.size import Size
from bedrock.value_table import ValueTable
from bedrock.value_table.row import ValueRow


class SizeCode(ValueRow):
    """One row of a size set: the selector value that picks a size. The row goes by the size's name."""

    size: Ref[Size]

    def names(self) -> tuple[str, ...]:
        return (self.size.get().identity,)

    @property
    def target(self) -> Size:
        return self.size.get()


class SizeSet(ValueTable[SizeCode], NamedByKeyMixin):
    """The values a size selector field encodes. In size.yaml its value is the list of its rows."""

    @classmethod
    def keyed(cls, key: str, body: Any) -> Any:
        return {"name": key, "rows": body} if isinstance(body, list) else super().keyed(key, body)
