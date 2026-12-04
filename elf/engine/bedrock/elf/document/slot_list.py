"""The table of a slot list: each slot's offset, name and meaning, and with indexed its entry number."""

from __future__ import annotations

from bedrock.elf.slot_list import SlotList
from bedrock.generator.document import Render
from bedrock.slot import SLOT_BYTES


def slots(render: Render, slot_list: SlotList, caption: str, indexed: bool) -> str:
    placed, size = slot_list.layout()
    rows = [
        (placed_slot.offset // SLOT_BYTES, f"+0x{placed_slot.offset:02x}", slot)
        for placed_slot, slot in zip(placed, slot_list.slots, strict=True)
    ]
    return render.template("slots.tex.j2", slot_list=slot_list, caption=caption, indexed=indexed, rows=rows, size=size)
