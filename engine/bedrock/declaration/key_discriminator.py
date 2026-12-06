"""The choice of a union branch by the key that marks it."""

from collections.abc import Mapping
from typing import cast


class KeyDiscriminator:
    """Chooses a branch of a union by the key a YAML mapping writes, or by the class of a value already read. Pass it to
    pydantic's `Discriminator`.

    `marks` maps each key that marks a branch to that branch's class; the key is also the branch's tag. A mapping that
    writes exactly one of the keys takes that branch, and one that writes several takes none. A mapping that writes none
    of them, and a value that is not an instance of a marked class, takes the `default` branch, or none without it.
    """

    __slots__ = ("_default", "_marks")

    def __init__(self, marks: Mapping[str, type[object]], default: str | None = None) -> None:
        self._marks = marks
        self._default = default

    # pydantic names the discriminator by `__name__` when it builds the union's validator.
    @property
    def __name__(self) -> str:
        return f"{type(self).__name__}({', '.join(self._marks)})"

    def __call__(self, value: object) -> str | None:
        if isinstance(value, Mapping):
            written = [key for key in self._marks if key in cast(Mapping[str, object], value)]
            if len(written) > 1:
                return None
            return written[0] if written else self._default
        for key, branch in self._marks.items():
            if isinstance(value, branch):
                return key
        return self._default
