"""A list whose items each have a name, and no name is written twice."""

from collections.abc import Sequence
from typing import Annotated, Protocol

from pydantic import AfterValidator


class Named(Protocol):
    """An item a list collection can hold: it has a name."""

    @property
    def name(self) -> str: ...


def _distinct[ItemT: Named](items: Sequence[ItemT]) -> Sequence[ItemT]:
    names = [item.name for item in items]
    repeated = sorted({name for name in names if names.count(name) > 1})
    if repeated:
        raise ValueError(f"names written twice: {repeated}")
    return items


type ListCollection[ItemT: Named] = Annotated[Sequence[ItemT], AfterValidator(_distinct)]
