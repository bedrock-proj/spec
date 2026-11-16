from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field, PrivateAttr


class Entity(BaseModel):
    """Something other declarations point at by path. It declares its own name.

    Its path is the path of the collection it is in, then /name (or #name inside a file).
    """

    model_config = ConfigDict(extra="forbid")

    name: str = Field(pattern=r"^[A-Za-z0-9_]+$")

    _path: str = PrivateAttr(default="")

    @property
    def path(self) -> str:
        if not self._path:
            raise RuntimeError(f"{type(self).__name__} has no path yet")
        return self._path
