from pydantic import ValidationInfo, model_validator

from bedrock.declaration.main import Declaration, validate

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
