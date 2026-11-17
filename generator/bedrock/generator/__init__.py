"""The common part of the document generator: fragments that declarations render and the documents chapter prose
assembles. It knows the engine's entities, not the ISA's types; a spec's own pieces register its fragments.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

TEMPLATES = Path(__file__).parent / "templates"

# What a fragment call's path names: the object there and a tag that tells collections apart (their kind), or None.
Lookup = Callable[[str], tuple[Any, Any] | None]


@dataclass(frozen=True)
class Fragment:
    """What \\BedrockFragment{<path>}{<name>} becomes. target is the entity type the path names, or the tag of the
    collection it names; render returns LaTeX.
    """

    target: Any
    name: str
    render: Callable[[Any, Any], str]

    def matches(self, found: Any, tag: Any) -> bool:
        if tag is not None:
            return self.target is tag
        return isinstance(self.target, type) and isinstance(found, self.target)
