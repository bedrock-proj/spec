"""Sign-extension field at the top of a linear address layout (D5)."""

from __future__ import annotations

from typing import Literal

from bedrock.page_table.field import AddressField


class SignField(AddressField):
    """Linear-address sign-extension field."""

    kind: Literal["sign"]
