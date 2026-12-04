"""Unit tests for ruamel.yaml round-trip location tracking and ValidationError mapping."""

from __future__ import annotations

from pathlib import Path

import pytest
from pydantic import BaseModel, Field, ValidationError

from bedrock.declaration.error import LoadError
from bedrock.declaration.source import locate, read_yaml, validation_error


class _Inner(BaseModel):
    count: int = Field(gt=0)


class _Outer(BaseModel):
    name: str
    nested: _Inner


def test_read_yaml_reports_syntax_error_line_and_col(tmp_path: Path) -> None:
    bad = tmp_path / "broken.yaml"
    bad.write_text("name: good\nitems: [1, 2\n", encoding="utf-8")

    with pytest.raises(LoadError) as exc:
        read_yaml(tmp_path, "broken.yaml")
    assert exc.value.file == "broken.yaml"
    assert exc.value.line is not None and exc.value.line >= 2


def test_validation_error_maps_nested_ruamel_line_and_col(tmp_path: Path) -> None:
    target = tmp_path / "item.yaml"
    target.write_text("name: ok\nnested:\n  count: 0\n", encoding="utf-8")

    data = read_yaml(tmp_path, "item.yaml")
    assert locate(data, ("nested", "count")) == (3, 10)

    with pytest.raises(ValidationError) as val_exc:
        _Outer.model_validate(data)
    mapped = validation_error(val_exc.value, data, "item.yaml", path="isa/ITEM")
    assert mapped.file == "item.yaml"
    assert mapped.path == "isa/ITEM"
    assert mapped.line == 3
    assert mapped.col == 10
    assert "item.yaml:3:10: isa/ITEM:" in str(mapped)
