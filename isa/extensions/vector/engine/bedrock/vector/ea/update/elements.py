"""VEA index register autoupdate rule (`element_count`, D5, U-083)."""

from __future__ import annotations

from bedrock.ea.update import UpdateRule


class ElementsUpdate(UpdateRule):
    """Postincrement/predecrement index register by the active vector element count."""

    name = "element_count"
