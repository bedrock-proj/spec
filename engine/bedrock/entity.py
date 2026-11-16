from __future__ import annotations

from typing import Any, ClassVar

from pydantic import BaseModel, ConfigDict, Field, PrivateAttr


class Entity(BaseModel):
    """Something other declarations point at by path. It declares its own name.

    Its path is the path of the collection it is in, then /name (or #name inside a file).
    """

    model_config = ConfigDict(extra="forbid")

    name: str = Field(pattern=r"^[A-Za-z0-9_]+$")

    # In a collection written as a map, the map key is the name (sizes, size sets, opcode spaces).
    named_by_key: ClassVar[bool] = False

    _path: str = PrivateAttr(default="")

    @classmethod
    def keyed(cls, key: str, body: Any) -> Any:
        """The data of a member written under map key key, when named_by_key."""
        return {"name": key, **body} if isinstance(body, dict) else body

    @property
    def path(self) -> str:
        if not self._path:
            raise RuntimeError(f"{type(self).__name__} has no path yet")
        return self._path
