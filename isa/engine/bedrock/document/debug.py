"""Debug triggers: the words of a trigger slot and the layout of each word that has fields."""

from __future__ import annotations

from bedrock.debug import TriggerSlot
from bedrock.document.layout import named, render_layout
from bedrock.generator.document import Render


def words(render: Render, slot: TriggerSlot) -> str:
    """The bank that selects each word through DTRSEL, then the diagram and field table of each word with fields."""
    layouts = [
        render_layout(render, named(word, "Word"), word.layout, dict(word.fields.labelled()))
        for word in slot.words
        if word.layout is not None
    ]
    return render.template("trigger_slot.tex.j2", slot=slot, layouts=layouts)
