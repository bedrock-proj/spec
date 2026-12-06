from pydantic import ValidationInfo, model_validator

from bedrock.declaration.main import Declaration, load, read_yaml, validate
from bedrock.isa.declaration.trigger_slot import TriggerSlotDeclaration
from tests.specification import ISA

_seen: list[object] = []


class _Recording(Declaration):
    @model_validator(mode="before")
    @classmethod
    def _record(cls, data: object, info: ValidationInfo) -> object:
        _seen.append(info.context)
        return data


def test_validate_passes_a_fresh_context() -> None:
    _seen.clear()
    validate(_Recording, {})
    validate(_Recording, {})
    first, second = _seen
    assert isinstance(first, dict)
    assert isinstance(second, dict)
    assert first is not second


def test_load_reads_the_file_its_type_names() -> None:
    # Validated at the directory, the expected declaration holds its file's references, as the loaded one does.
    expected = validate(TriggerSlotDeclaration, read_yaml(ISA / "trigger_slot.yaml"), ISA)
    assert load(TriggerSlotDeclaration, ISA) == expected
