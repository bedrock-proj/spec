"""Autoupdate rule advancing by operand interpretation width in bytes (`scale`, D5)."""

from __future__ import annotations

from bedrock.ea.update import UpdateRule


class ScaleUpdate(UpdateRule):
    """Step base/index by the operand interpretation byte scale."""

    name = "scale"
