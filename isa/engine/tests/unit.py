"""Unit tests for `Unit` declarations and dependency ordering (D5, Q9)."""

from __future__ import annotations

from pathlib import Path as FsPath

import pytest
from pydantic import ValidationError

from bedrock.cpuid.field.predicate import PredicateField
from bedrock.declaration.path import Path
from bedrock.declaration.specification import Spec, resolve_references
from bedrock.size import Size
from bedrock.unit import Unit


class _Spec(Spec):
    pass


def _seed_unit_refs(spec: Spec) -> None:
    word = Size.model_validate({"name": "Q", "title": "Quadword", "bytes": 8})
    word.bind_location(Path.parse("isa/SIZE#Q"), "isa/size.yaml", Path.parse("isa"))
    spec.register(word)

    for _idx, name in enumerate(("EXT_A", "EXT_B")):
        pred = PredicateField.model_validate({"name": name, "kind": "predicate", "description": f"Feature {name}."})
        pred.bind_location(Path.parse(f"isa/CPUID#{name}"), "isa/cpuid.yaml", Path.parse("isa"))
        spec.register(pred)


def test_unit_roles_and_transitive_dependencies() -> None:
    spec = _Spec(FsPath("."), Path.parse("isa"))
    _seed_unit_refs(spec)

    base = Unit.model_validate({"name": "BASE", "description": "Base ISA.", "word": "isa/SIZE#Q"})
    base.bind_location(Path.parse("isa"), "isa/base.yaml", Path.parse("isa"))
    spec.register(base)

    ext_a = Unit.model_validate({"name": "EXT_A", "description": "Extension A.", "availability": "isa/CPUID#EXT_A"})
    ext_a.bind_location(Path.parse("isa/extensions/EXT_A"), "isa/extensions/a/extension.yaml", Path.parse("isa"))
    spec.register(ext_a)

    ext_b = Unit.model_validate(
        {
            "name": "EXT_B",
            "description": "Extension B.",
            "availability": "isa/CPUID#EXT_B",
            "depends": ["isa/extensions/EXT_A"],
        }
    )
    ext_b.bind_location(Path.parse("isa/extensions/EXT_B"), "isa/extensions/b/extension.yaml", Path.parse("isa"))
    spec.register(ext_b)

    resolve_references(spec)

    assert base.is_base
    assert base.root_dir == "isa"
    assert not ext_a.is_base
    assert ext_b.package_name == "b"
    assert ext_b.dependencies() == (ext_a,)


def test_unit_validation_rejects_invalid_base_and_extension_fields() -> None:
    with pytest.raises(ValidationError, match="must declare architectural word size"):
        Unit.model_validate({"name": "BASE", "description": "Missing word."})

    with pytest.raises(ValidationError, match="cannot declare depends"):
        Unit.model_validate(
            {
                "name": "BASE",
                "description": "Bad depends.",
                "word": "isa/SIZE#Q",
                "depends": ["isa/extensions/FP"],
            }
        )

    with pytest.raises(ValidationError, match="cannot override base word size"):
        Unit.model_validate(
            {
                "name": "FP",
                "description": "Bad word.",
                "availability": "isa/CPUID#FP",
                "word": "isa/SIZE#Q",
            }
        )
