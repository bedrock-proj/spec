"""Loading error carrying declaration path and YAML source location."""

from __future__ import annotations


class LoadError(Exception):
    """Error raised when reading, parsing, resolving, or validating declarations fails."""

    def __init__(
        self,
        message: str,
        *,
        path: str | None = None,
        file: str | None = None,
        line: int | None = None,
        col: int | None = None,
    ) -> None:
        self.message = message
        self.path = path
        self.file = file
        self.line = line
        self.col = col

        parts: list[str] = []
        if file is not None:
            loc = file
            if line is not None:
                loc = f"{loc}:{line}" if col is None else f"{loc}:{line}:{col}"
            parts.append(loc)
        if path is not None:
            parts.append(path)
        parts.append(message)
        super().__init__(": ".join(parts))
