"""The sentences that the ELF ABI document writes beside generated tables (elf/words.yaml, Q14, D15). A sentence names
each value that it shows as a slot in braces, which the template fills from the declaration it describes.
"""

from __future__ import annotations

import string
from dataclasses import dataclass
from typing import Annotated

from pydantic import AfterValidator, PlainValidator

from bedrock.declaration.entity import Entity
from bedrock.declaration.kind import Kind
from bedrock.declaration.tex_text import TexText


@dataclass(frozen=True)
class Sentence:
    """A sentence with named slots: literals[i] comes before slots[i], and the last literal ends the sentence."""

    literals: tuple[TexText, ...]
    slots: tuple[str, ...]


def _parse(value: object) -> Sentence:
    """The sentence that value writes, with `{slot}` for each slot and `{{`, `}}` for a brace."""
    if not isinstance(value, str) or not value:
        raise ValueError("a sentence is a string")
    literals: list[TexText] = []
    slots: list[str] = []
    for literal, slot, spec, conversion in string.Formatter().parse(value):
        literals.append(TexText(literal))
        if slot is None:
            continue
        if not slot.isidentifier() or spec or conversion is not None:
            raise ValueError(f"{{{slot}}} in {value!r} is not a slot name")
        slots.append(slot)
    if len(literals) == len(slots):
        literals.append(TexText(""))
    return Sentence(tuple(literals), tuple(slots))


@dataclass(frozen=True)
class Slots:
    """The slots that a sentence has, each once."""

    names: tuple[str, ...]

    def __call__(self, sentence: Sentence) -> Sentence:
        if sorted(sentence.slots) != sorted(self.names):
            raise ValueError(f"the sentence has the slots {', '.join(self.names)}, each once")
        return sentence


type SentenceText = Annotated[Sentence, PlainValidator(_parse)]


class ElfWords(Entity):
    """The sentences of the ELF ABI document. record introduces the entries of a word record, plt the entry of the
    procedure linkage table, bit_set and value_set the table of a set of program property bits or values.
    """

    record: Annotated[SentenceText, AfterValidator(Slots(("bytes", "align")))]
    plt: Annotated[SentenceText, AfterValidator(Slots(("bytes", "align")))]
    bit_set: Annotated[SentenceText, AfterValidator(Slots(("properties",)))]
    value_set: Annotated[SentenceText, AfterValidator(Slots(("properties",)))]


WORDS: Kind[ElfWords] = Kind(model=ElfWords, file="words.yaml", required=True)
