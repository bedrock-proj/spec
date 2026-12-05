"""Page-table walk level index field inside a linear address layout (D5)."""

from __future__ import annotations

from typing import Literal

from bedrock.page_table.field import AddressField


class IndexField(AddressField):
    """Linear-address field indexing one level of a page-table hierarchy."""

    kind: Literal["index"]
