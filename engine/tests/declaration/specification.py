"""Unit tests for Entity, Collection, Kind, Spec, Augment, Mixin composition, topological order, and refs."""

from __future__ import annotations

from pathlib import Path as FsPath

import pytest
from pydantic import BaseModel

from bedrock.declaration.augment import Augment, merge_layout_pattern
from bedrock.declaration.entity import Entity
from bedrock.declaration.error import LoadError
from bedrock.declaration.kind import Kind
from bedrock.declaration.path import Path
from bedrock.declaration.reference import Ref
from bedrock.declaration.specification import (
    Spec,
    compose_model,
    load_directory,
    load_file,
    resolve_references,
    topological_order,
)


class _Widget(Entity):
    value: int
    other: Ref[_Widget] | None = None


class _ExtraMixin(BaseModel):
    tag: str


class _DemoSpec(Spec):
    pass


def test_entity_identity_and_spec_abstractness(tmp_path: FsPath) -> None:
    with pytest.raises(TypeError, match="abstract"):
        Spec(tmp_path, Path.parse("isa"))

    with pytest.raises(ValueError, match="declare an identifier"):
        _Widget.model_validate({"name": "bad name", "value": 1})

    named = _Widget.model_validate({"name": "Good Name", "identifier": "GOOD_NAME", "value": 1})
    assert named.identity == "GOOD_NAME"
    assert named.display_name == "Good Name"
    assert not named.is_architectural_name


def test_load_file_directory_augment_and_visibility(tmp_path: FsPath) -> None:
    (tmp_path / "isa/widgets/alpha").mkdir(parents=True)
    (tmp_path / "isa/widgets/widget.yaml").write_text("- alpha\n", encoding="utf-8")
    (tmp_path / "isa/widgets/alpha/widget.yaml").write_text("name: ALPHA\nvalue: 7\n", encoding="utf-8")

    (tmp_path / "isa/extensions/ext/widgets/beta").mkdir(parents=True)
    (tmp_path / "isa/extensions/ext/widgets/widget.yaml").write_text("- beta\n", encoding="utf-8")
    (tmp_path / "isa/extensions/ext/widgets/beta/widget.yaml").write_text(
        "name: BETA\nvalue: 9\nother: isa/widgets/ALPHA\n", encoding="utf-8"
    )

    (tmp_path / "isa/extensions/ext/single.yaml").write_text(
        "augments: isa/widgets/ALPHA\nvalue: 8\n", encoding="utf-8"
    )

    base_path = Path.parse("isa")
    ext_path = Path.parse("isa/extensions/EXT")
    spec = _DemoSpec(tmp_path, base_path)
    kind = Kind(model=_Widget, plural="widgets", noun="widget")
    augments: list[Augment] = []

    base_coll = load_directory(spec, kind, "isa", base_path, augments=augments)
    assert len(base_coll) == 1

    ext_model = compose_model(_Widget, ())
    ext_coll = load_directory(spec, kind, "isa/extensions/ext", ext_path, model=ext_model, augments=augments)
    assert len(ext_coll) == 1

    fixed_kind = Kind(model=_Widget, file="single.yaml")
    assert load_file(spec, fixed_kind, "isa/extensions/ext", ext_path, augments=augments) is None
    assert len(augments) == 1
    assert augments[0].target == Path.parse("isa/widgets/ALPHA")

    resolve_references(spec, visible=lambda owner: {owner, base_path})
    assert ext_coll[0].other is not None
    assert ext_coll[0].other.target is base_coll[0]

    # Visibility violation check
    (tmp_path / "isa/widgets/alpha/extra.yaml").write_text(
        "name: SECRET\nvalue: 1\nother: isa/extensions/EXT/widgets/BETA\n", encoding="utf-8"
    )
    assert load_file(spec, Kind(model=_Widget, file="widgets/alpha/extra.yaml"), "isa", base_path) is not None
    with pytest.raises(LoadError, match="not visible"):
        resolve_references(spec, visible=lambda owner: {owner})


def test_compose_model_topological_order_and_layout_merge() -> None:
    composed = compose_model(_Widget, (_ExtraMixin,))
    inst = composed.model_validate({"name": "X", "value": 1, "tag": "fp"})
    assert isinstance(inst, _Widget)
    assert isinstance(inst, _ExtraMixin)
    assert inst.tag == "fp"

    assert topological_order({"b": ("a",), "a": (), "c": ("b",)}) == ("a", "b", "c")
    with pytest.raises(LoadError, match="dependency cycle"):
        topological_order({"a": ("b",), "b": ("a",)})

    assert merge_layout_pattern("__AA", "1___", "ext.yaml") == "1_AA"
    with pytest.raises(LoadError, match="collides"):
        merge_layout_pattern("0_AA", "1___", "ext.yaml")
