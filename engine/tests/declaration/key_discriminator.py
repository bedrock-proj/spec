from pydantic import Field

from bedrock.declaration.key_discriminator import KeyDiscriminator
from bedrock.declaration.main import Declaration


class _Register(Declaration):
    register_: str = Field(alias="register")


class _Named(Declaration):
    name: str


class _Value(Declaration):
    value: int


CHOOSE = KeyDiscriminator({"register": _Register, "value": _Value}, default="named")
EXACT = KeyDiscriminator({"register": _Register, "value": _Value})


def test_a_mapping_takes_the_branch_its_key_marks() -> None:
    assert CHOOSE({"register": "R0"}) == "register"
    assert CHOOSE({"value": 1}) == "value"


def test_a_mapping_without_a_marked_key_takes_the_default() -> None:
    assert CHOOSE({"name": "N"}) == "named"
    assert EXACT({"name": "N"}) is None


def test_a_mapping_with_two_marked_keys_takes_none() -> None:
    assert CHOOSE({"register": "R0", "value": 1}) is None


def test_a_value_already_read_goes_by_its_class() -> None:
    assert CHOOSE(_Register(register="R0")) == "register"
    assert CHOOSE(_Named(name="N")) == "named"
    assert EXACT(_Named(name="N")) is None
    assert CHOOSE("word") == "named"


def test_names_its_keys() -> None:
    assert CHOOSE.__name__ == "KeyDiscriminator(register, value)"
