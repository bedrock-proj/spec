from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Protocol, runtime_checkable

from pydantic import BaseModel


@dataclass(frozen=True)
class SchemaExtension:
    """Required fields an owner adds to a declaration type. Only declarations of that owner and of the owners that
    depend on it take them; to everything else they are unknown keys.
    """

    target: type[BaseModel]
    fields: dict[str, Any]


@runtime_checkable
class ExtendingValidation(Protocol):
    """The validation context of a load: a declaration type with the fields that the owners visible to the declaring
    owner add.
    """

    def extended[M: BaseModel](self, model: type[M]) -> type[M]: ...
