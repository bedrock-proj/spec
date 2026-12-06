"""A list whose items each have a name, and no name is written twice."""

from collections import Counter
from collections.abc import Iterable, Sequence
from typing import Annotated, Protocol

from pydantic import AfterValidator


class Named(Protocol):
    """An item a list collection can hold: it has a name."""

    @property
    def name(self) -> str: ...


def repeated_items(items: Iterable[str]) -> list[str]:
    """The strings that `items` holds more than once, each once, sorted."""
    return sorted(item for item, count in Counter(items).items() if count > 1)


def _distinct[ItemT: Named](items: Sequence[ItemT]) -> Sequence[ItemT]:
    repeated = repeated_items(item.name for item in items)
    if repeated:
        raise ValueError(f"names written twice: {repeated}")
    return items


type ListCollection[ItemT: Named] = Annotated[Sequence[ItemT], AfterValidator(_distinct)]
