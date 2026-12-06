import pytest
from pydantic import ValidationError

from bedrock.declaration.layout.main import GenericBitLayoutPatternDeclaration
from bedrock.declaration.main import load
from bedrock.isa.declaration.trigger_slot import TriggerSlotDeclaration, TriggerSlotWordDeclaration
from tests.specification import ISA


def test_trigger_slot_words_read() -> None:
    words = load(TriggerSlotDeclaration, ISA / "trigger_slot.yaml").words
    assert [(word.name, word.bank) for word in words] == [("CONFIG", 0), ("LOW", 1), ("HIGH", 2)]


def test_layout_is_optional() -> None:
    words = load(TriggerSlotDeclaration, ISA / "trigger_slot.yaml").words
    layout = words[0].layout
    assert isinstance(layout, GenericBitLayoutPatternDeclaration) and layout.fields[0].name == "VALID"
    assert words[1].layout is None


def test_rejects_a_word_without_bank() -> None:
    with pytest.raises(ValidationError):
        TriggerSlotWordDeclaration.model_validate({"name": "LOW", "description": "d"})
