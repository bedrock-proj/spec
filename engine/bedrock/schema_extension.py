from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from pydantic import BaseModel


@dataclass(frozen=True)
class SchemaExtension:
    """Required fields an owner adds to a declaration type. Only declarations of that owner and of the owners that
    depend on it take them; to everything else they are unknown keys.
    """

    target: type[BaseModel]
    fields: dict[str, Any]
