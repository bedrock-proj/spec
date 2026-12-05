"""Autoupdate rule advancing by unscaled element count (`one`, D5)."""

from __future__ import annotations

from bedrock.ea.update import UpdateRule


class OneUpdate(UpdateRule):
    """Step index register by 1 before scaling."""

    name = "one"
