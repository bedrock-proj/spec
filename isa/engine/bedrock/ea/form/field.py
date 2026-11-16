from __future__ import annotations

from pydantic import ConfigDict

from bedrock.register.group_selector import GroupSelectorMixin


class EaField(GroupSelectorMixin):
    """A register field of an EA encoding."""

    model_config = ConfigDict(extra="forbid")
