"""The trigger-slot kind: debug/trigger_slot.yaml declares the words of a slot."""

from __future__ import annotations

from bedrock.debug import WORD_BITS, TriggerSlot
from bedrock.errors import LoadError
from bedrock.loader.context import LoadContext
from bedrock.loader.kind import DeclarationKind
from bedrock.unit import Unit


class TriggerSlotKind(DeclarationKind[Unit, TriggerSlot]):
    def check(self, context: LoadContext, unit: Unit, slot: TriggerSlot) -> None:
        for word in slot.words:
            if word.layout is not None and word.layout.width != WORD_BITS:
                raise LoadError(f"{word.path}: a trigger word has a {WORD_BITS}-bit layout")


TRIGGER_SLOT = TriggerSlotKind("trigger_slot", "debug/trigger_slot.yaml", TriggerSlot, concept="debug")
