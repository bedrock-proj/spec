from pathlib import Path

import pytest

from bedrock.identifier_string.main import SPECIFICATION, engine_sources, find_identifier_strings


def _constructs(source: str) -> list[str]:
    return [finding.construct for finding in find_identifier_strings(Path("x.py"), source)]


@pytest.mark.parametrize(
    ("source", "construct"),
    [
        ("type(x).__name__", ".__name__"),
        ("x.__qualname__", ".__qualname__"),
        ("x.__module__", ".__module__"),
        ("x.__annotations__", ".__annotations__"),
        ("x.__dict__", ".__dict__"),
        ("Model.model_fields", ".model_fields"),
        ("model.model_fields_set", ".model_fields_set"),
        ("Model.model_computed_fields", ".model_computed_fields"),
        ("typing.get_type_hints(x)", ".get_type_hints"),
        ("getattr(x, 'a')", "getattr"),
        ("setattr(x, 'a', 1)", "setattr"),
        ("hasattr(x, 'a')", "hasattr"),
        ("delattr(x, 'a')", "delattr"),
        ("vars(x)", "vars"),
        ("dir(x)", "dir"),
        ("__name__", "__name__"),
        ("import inspect", "import inspect"),
        ("import importlib.util", "import importlib.util"),
        ("from importlib import import_module", "import importlib"),
        ("from dataclasses import fields", "import dataclasses.fields"),
        ("dataclasses.fields(x)", "dataclasses.fields"),
        ("from operator import attrgetter", "import operator.attrgetter"),
        ("operator.methodcaller('a')", "operator.methodcaller"),
    ],
)
def test_finds(source: str, construct: str) -> None:
    assert _constructs(source) == [construct]


@pytest.mark.parametrize(
    "source",
    [
        "x.name",
        "self.fields",
        "from dataclasses import dataclass",
        "from typing import get_args",
        "def __name__(self) -> str: ...",
        "'__name__'",
    ],
)
def test_passes(source: str) -> None:
    assert _constructs(source) == []


def test_reads_the_engine_roots_and_the_tools_without_tests() -> None:
    sources = engine_sources()
    root = SPECIFICATION
    for expected in (
        "engine/bedrock/declaration/main.py",
        "isa/engine/bedrock/isa/declaration/instruction/main.py",
        "isa/extensions/VECTORFP/engine/bedrock/vectorfp/declaration/instruction/main.py",
        "elf/engine/bedrock/elf/declaration/plt.py",
        "c/abi/engine/bedrock/c_abi/declaration/types.py",
        "tools/bedrock/identifier_string/main.py",
    ):
        assert root / expected in sources
    assert not any("tests" in path.relative_to(root).parts for path in sources)


def test_the_engine_turns_no_identifier_into_a_string() -> None:
    findings = [
        str(finding) for path in engine_sources() for finding in find_identifier_strings(path, path.read_text())
    ]
    assert findings == []
