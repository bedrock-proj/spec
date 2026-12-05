"""Abstract autoupdate rule for effective-address index/base updates (D5)."""

from __future__ import annotations

from abc import ABC
from typing import ClassVar


class UpdateRule(ABC):
    """Named autoupdate amount applied by postincrement/predecrement EA forms."""

    name: ClassVar[str]
