"""Unit tests for CPUID classes, leaves, indices, fields, headers, and discovery leaves."""

from __future__ import annotations

from pathlib import Path as FsPath

import pytest
from pydantic import ValidationError

from bedrock.cpuid import (
    CpuidClass,
    CpuidHeader,
    CpuidIndex,
    CpuidLeaf,
    NumberField,
    PredicateField,
    discovery_leaves,
)
from bedrock.declaration.error import LoadError
from bedrock.declaration.key.name import Name
from bedrock.declaration.kind import Kind
from bedrock.declaration.path import Path
from bedrock.declaration.specification import Spec, load_directory, load_file, resolve_references
from bedrock.size import Size, load_size_declaration
from bedrock.value_table import Row, ValueTable

SPEC_ROOT = FsPath(__file__).resolve().parents[3]


class _DummySpec(Spec):
    pass


def _load_real_cpuid(spec: Spec) -> list[CpuidClass]:
    base_size = load_size_declaration(spec, "isa", Path.parse("isa"))
    assert base_size is not None

    classes = load_directory(
        spec,
        Kind(model=CpuidClass, plural="classes", noun="class"),
        "isa/cpuid",
        Path.parse("isa/cpuid"),
    )
    for cpuid_class in classes:
        class_dir = FsPath(cpuid_class.source_file).parent.as_posix()
        leaves = load_directory(
            spec,
            Kind(model=CpuidLeaf, plural="leaves", noun="leaf", path_segment=""),
            class_dir,
            cpuid_class.path,
        )
        cpuid_class.leaves = leaves
        for leaf in leaves:
            leaf_dir = FsPath(leaf.source_file).parent.as_posix()
            indices = load_directory(
                spec,
                Kind(model=CpuidIndex, plural="indices", noun="index", path_segment="", required=False),
                leaf_dir,
                leaf.path,
            )
            leaf.indices = indices
            for cpuid_index in indices:
                assert cpuid_index.layout is not None
                cpuid_index.register_fields(spec)
                idx_dir = FsPath(cpuid_index.source_file).parent.as_posix()
                for vt in cpuid_index.value_tables:
                    loaded_vt = load_file(
                        spec,
                        Kind(model=ValueTable[Row], file=f"{vt}.yaml", path_segment=""),
                        idx_dir,
                        cpuid_index.path,
                    )
                    assert loaded_vt is not None
                    loaded_vt.register_rows(spec)
    resolve_references(spec)
    return list(classes)


def test_load_real_cpuid_tree_headers_discovery_and_validation() -> None:
    spec = _DummySpec(SPEC_ROOT, Path.parse("isa"))
    classes = _load_real_cpuid(spec)
    word_bits = spec.require(Path.parse("isa/SIZE#Q"), Size).bits
    assert word_bits == 64

    for cpuid_class in classes:
        cpuid_class.check_leaves(word_bits)

    assert [f.name for f in CpuidHeader.for_leaf(0, 0)] == ["MAX_CLASS", "MAX_LEAF", "MAX_INDEX"]
    assert [f.name for f in CpuidHeader.for_leaf(1, 0)] == ["MAX_LEAF", "MAX_INDEX"]
    assert [f.name for f in CpuidHeader.for_leaf(2, 1)] == ["MAX_INDEX"]

    ext_class = spec.require(Path.parse("isa/cpuid/classes/EXTENSION"), CpuidClass)
    ext_dir = ext_class.leaf_by_number(0)
    assert ext_dir is not None
    found_leaves = discovery_leaves(ext_dir, word_bits)
    assert {p.leaf: leaf for p, leaf in found_leaves.items()} == {
        "FP": 1,
        "FPTRANSA": 2,
        "VECTOR": 3,
        "VECTORFP": 4,
        "WAIT": 5,
        "CFI": 6,
    }

    desc = spec.require(
        Path.parse("isa/cpuid/classes/IMPLEMENTATION/CACHE_TOPOLOGY/DESCRIPTORS"),
        CpuidIndex,
    )
    assert desc.layout is not None
    level_field = desc.layout.field_for("V")
    assert isinstance(level_field, NumberField)
    resolved_range = desc.field_range(level_field)
    assert resolved_range is not None and (resolved_range.start, resolved_range.end) == (1, 15)
    assert desc.layout.field_for("S").tbd is True
    feat_path = Path.parse("isa/cpuid/classes/EXTENSION/EXTENSION_DIRECTORY/FEATURES#FP")
    assert isinstance(spec.get(feat_path), PredicateField)


def test_cpuid_validation_rejects_bad_predicate_width_value_and_overlapping_spans() -> None:
    with pytest.raises(ValidationError, match="predicate CPUID field must be 1 bit wide"):
        CpuidIndex.model_validate(
            {
                "name": "BAD_PRED",
                "index": 1,
                "description": "Invalid predicate width.",
                "layout": "____PP",
                "fields": {"P": {"name": "FLAG", "kind": "predicate"}},
            }
        )

    bad_width = CpuidIndex.model_validate(
        {
            "name": "BAD_WIDTH",
            "index": 1,
            "description": "Too short.",
            "layout": "P",
            "fields": {"P": {"name": "F", "kind": "predicate"}},
        }
    )
    bad_width.bind_location(Path.parse("isa/cpuid/BAD_WIDTH"), "b.yaml", Path.parse("isa"))
    with pytest.raises(LoadError, match="layout is 1 bits"):
        bad_width.check_result(64)

    overlap_a = CpuidIndex.model_validate(
        {
            "name": "A",
            "index": {"start": 1, "end": 4},
            "description": "First.",
            "layout": "_" * 63 + "P",
            "fields": {"P": {"name": "FA", "kind": "predicate"}},
        }
    )
    overlap_a.bind_location(Path.parse("isa/cpuid/L/indices/A"), "a.yaml", Path.parse("isa"))
    overlap_b = CpuidIndex.model_validate(
        {
            "name": "B",
            "index": {"start": 3, "end": 5},
            "description": "Overlap.",
            "layout": "_" * 63 + "P",
            "fields": {"P": {"name": "FB", "kind": "predicate"}},
        }
    )
    overlap_b.bind_location(Path.parse("isa/cpuid/L/indices/B"), "b.yaml", Path.parse("isa"))
    leaf = CpuidLeaf.model_validate({"name": "L", "leaf": 0, "description": "Overlap test."})
    leaf.bind_location(Path.parse("isa/cpuid/L"), "l.yaml", Path.parse("isa"))
    leaf.indices.add(overlap_a, Name(overlap_a.identity))
    leaf.indices.add(overlap_b, Name(overlap_b.identity))
    with pytest.raises(LoadError, match="CPUID index ranges overlap"):
        leaf.check_indices(64)
