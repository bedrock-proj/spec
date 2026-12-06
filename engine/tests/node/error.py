from pathlib import Path

from pydantic import ValidationError

from bedrock.node.error import SpecificationTreeError
from bedrock.node.failure import NodeFailure


def test_no_failures_make_no_error() -> None:
    assert SpecificationTreeError.of("fails", []) is None


def test_the_failures_of_one_file_are_one_validation_error_each_reported_once() -> None:
    first = NodeFailure(Path("a.yaml"), "reference_unresolved", "no X in isa", "isa/X")
    second = NodeFailure(Path("b.yaml"), "slot_repeated", "twice")
    error = SpecificationTreeError.of("fails", [first, second, first])
    assert error is not None
    a, b = error.exceptions
    assert isinstance(a, ValidationError)
    assert isinstance(b, ValidationError)
    assert [a.title, b.title] == ["a.yaml", "b.yaml"]
    details = a.errors()
    assert [(detail["type"], detail["msg"], detail["input"]) for detail in details] == [
        ("reference_unresolved", "no X in isa", "isa/X")
    ]
    assert b.__notes__ == ["b.yaml"]
