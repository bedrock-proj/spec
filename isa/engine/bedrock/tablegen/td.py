"""Text of TableGen records."""

from __future__ import annotations

import re
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field

HEADER = "// Generated from the Bedrock specification. Do not edit.\n"


def string(text: str) -> str:
    return '"' + text.replace("\\", "\\\\").replace('"', '\\"') + '"'


def code(text: str) -> str:
    return "[{" + text + "}]"


def identifier(text: str) -> str:
    """A record name from a declaration name: letters, digits and underscores, not starting with a digit."""
    name = re.sub(r"[^A-Za-z0-9_]", "_", text)
    return name if not name[:1].isdigit() else "_" + name


def bits(value: int, width: int) -> str:
    return f"0b{value:0{width}b}" if width else "0"


def dag(operator: str, arguments: Iterable[str]) -> str:
    return f"({operator} " + ", ".join(arguments) + ")" if arguments else f"({operator})"


@dataclass
class Record:
    """def name : parents { body }, or an anonymous def when name is empty."""

    name: str
    parents: Sequence[str]
    body: list[str] = field(default_factory=list)

    def text(self) -> str:
        head = f"def {self.name}" if self.name else "def"
        head += " : " + ", ".join(self.parents) if self.parents else ""
        if not self.body:
            return head + ";\n"
        return head + " {\n" + "".join(f"  {line}\n" for line in self.body) + "}\n"


def file(records: Iterable[Record], classes: str = "") -> str:
    return HEADER + classes + "".join("\n" + record.text() for record in records)
