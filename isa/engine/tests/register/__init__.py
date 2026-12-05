"""Unit tests for registers, register groups, roles, formats, sets, and width rules."""

from __future__ import annotations

from pathlib import Path as FsPath

import pytest
from pydantic import ValidationError

from bedrock.control_register import ControlRegister
from bedrock.cpuid import CpuidClass, CpuidIndex, CpuidLeaf
from bedrock.declaration.array import expand_array
from bedrock.declaration.error import LoadError
from bedrock.declaration.key.name import Name
from bedrock.declaration.kind import Kind
from bedrock.declaration.path import Path
from bedrock.declaration.source import read_yaml
from bedrock.declaration.specification import Spec, load_directory, load_file, read_listing, resolve_references
from bedrock.layout.format import Format
from bedrock.register import Register, find_by_role
from bedrock.register.group import RegisterGroup
from bedrock.register.set import RegisterSet
from bedrock.register.width import WidthRule
from bedrock.role import Role
from bedrock.value_table import Row, ValueTable

SPEC_ROOT = FsPath(__file__).resolve().parents[4]


class _Spec(Spec):
    pass


class _DoubleWordRule(WidthRule):
    def bits(self, value: int) -> int:
        return value

    def values(self, spec: Spec) -> tuple[int, ...]:
        return (128, 256)

    def symbol_value(self, value: int) -> int:
        return value // 8


def _load_real_registers(spec: Spec) -> list[RegisterGroup]:
    # Minimal CPUID tree for register availability references (e.g. CYCLE#PRESENT)
    for cpuid_class in load_directory(
        spec, Kind(model=CpuidClass, plural="classes", noun="class"), "isa/cpuid", Path.parse("isa/cpuid")
    ):
        class_dir = FsPath(cpuid_class.source_file).parent.as_posix()
        for leaf in load_directory(
            spec, Kind(model=CpuidLeaf, plural="leaves", noun="leaf", path_segment=""), class_dir, cpuid_class.path
        ):
            leaf_dir = FsPath(leaf.source_file).parent.as_posix()
            for idx in load_directory(
                spec,
                Kind(model=CpuidIndex, plural="indices", noun="index", path_segment="", required=False),
                leaf_dir,
                leaf.path,
            ):
                idx.register_fields(spec)
                idx_dir = FsPath(idx.source_file).parent.as_posix()
                for vt in idx.value_tables:
                    table = load_file(
                        spec, Kind(model=ValueTable[Row], file=f"{vt}.yaml", path_segment=""), idx_dir, idx.path
                    )
                    assert table is not None
                    table.register_rows(spec)

    for fmt in load_directory(
        spec, Kind(model=Format, plural="formats", noun="format"), "isa/registers", Path.parse("isa/registers")
    ):
        fmt.register_fields(spec)

    bootpc = load_file(
        spec,
        Kind(model=ControlRegister, file="control_register.yaml", path_segment=""),
        "isa/control_registers/bootpc",
        Path.parse("isa/control_registers"),
    )
    assert bootpc is not None

    groups: list[RegisterGroup] = []
    reg_root = Path.parse("isa/registers")
    for group_name in read_listing(spec.root, "isa/registers/register.yaml"):
        group_rel = f"isa/registers/{group_name}/group.yaml"
        group_data = read_yaml(spec.root, group_rel)
        assert isinstance(group_data, dict)
        group = RegisterGroup.model_validate(group_data)
        group.bind_location(reg_root.child(group.identity), group_rel, Path.parse("isa"))
        spec.register(group)
        for reg_dir_name in read_listing(spec.root, f"isa/registers/{group_name}/register.yaml"):
            reg_rel = f"isa/registers/{group_name}/{reg_dir_name}/register.yaml"
            for item in expand_array(read_yaml(spec.root, reg_rel), reg_rel):
                reg = Register.model_validate(item)
                reg.bind_location(group.path.child(reg.identity), reg_rel, Path.parse("isa"))
                spec.register(reg)
                reg.register_fields(spec)
                group.members.add(reg, Name(reg.identity))
        groups.append(group)

    resolve_references(spec)
    return groups


def test_load_real_registers_roles_sets_and_validation() -> None:
    spec = _Spec(SPEC_ROOT, Path.parse("isa"))
    groups = _load_real_registers(spec)
    assert len(groups) == 8
    for group in groups:
        group.check_members(spec)

    general = spec.require(Path.parse("isa/registers/GENERAL"), RegisterGroup)
    assert general.bits == 64
    assert len(general.members) == 16
    assert general.member_by_encoding(5) is spec.require(Path.parse("isa/registers/GENERAL/R5"), Register)
    general.check_selector_width(4)
    with pytest.raises(LoadError, match="3-bit selector"):
        general.check_selector_width(3, where="R_FIELD")

    assert find_by_role(spec, Role.PROGRAM_COUNTER) is spec.require(Path.parse("isa/registers/SPECIAL/PC"), Register)
    assert find_by_role(spec, Role.STACK_POINTER) is spec.require(Path.parse("isa/registers/SPECIAL/SP"), Register)
    assert find_by_role(spec, Role.CODE_SEGMENT) is spec.require(Path.parse("isa/registers/SEGMENT/CS"), Register)
    assert find_by_role(spec, Role.STACK_SEGMENT) is spec.require(Path.parse("isa/registers/SEGMENT/SS"), Register)
    assert find_by_role(spec, Role.DATA_SEGMENT) is spec.require(Path.parse("isa/registers/SEGMENT/DS"), Register)
    assert find_by_role(spec, Role.FLAGS) is spec.require(Path.parse("isa/registers/STATE/FLAGS"), Register)

    cs = spec.require(Path.parse("isa/registers/SEGMENT/CS"), Register)
    assert cs.effective_layout is not None
    assert cs.effective_layout.width == 64

    rset_range = RegisterSet.model_validate({"start": "isa/registers/GENERAL/R2", "end": "isa/registers/GENERAL/R4"})
    rset_list = RegisterSet.model_validate(["isa/registers/GENERAL/R0", "isa/registers/GENERAL/R15"])
    resolve_references(spec)
    # Re-resolve refs inside newly validated sets via helper spec lookup or direct resolution:
    for rset in (rset_range, rset_list):
        for ref in rset.registers:
            ref.resolve(spec.require(ref.path, Register))
        if rset.start is not None and rset.end is not None:
            rset.start.resolve(spec.require(rset.start.path, Register))
            rset.end.resolve(spec.require(rset.end.path, Register))
    assert [r.identity for r in rset_range.expand(spec)] == ["R2", "R3", "R4"]
    assert [r.identity for r in rset_list.expand(spec)] == ["R0", "R15"]


def test_register_validation_failures() -> None:
    with pytest.raises(ValidationError, match="cannot declare both format and layout"):
        Register.model_validate(
            {"name": "BAD", "format": "isa/registers/formats/SEGMENT", "layout": "AA", "fields": {"A": {"name": "A"}}}
        )

    with pytest.raises(ValidationError, match="cannot be bool"):
        RegisterGroup.model_validate({"name": "BOOL", "width": True, "encoded": False})

    with pytest.raises(ValidationError, match="either registers or"):
        RegisterSet.model_validate({"registers": ["isa/A"], "start": "isa/A", "end": "isa/B"})

    rule_group_cls = RegisterGroup.with_width_rules({"VEC": _DoubleWordRule("VEC")})
    rule_group = rule_group_cls.model_validate({"name": "V", "width": "VEC", "encoded": True})
    rule_group.bind_location(Path.parse("isa/registers/V"), "g.yaml", Path.parse("isa"))
    bad_reg = Register.model_validate({"name": "V0", "encoding": 0, "layout": "AA", "fields": {"A": {"name": "F"}}})
    bad_reg.bind_location(Path.parse("isa/registers/V/V0"), "r.yaml", Path.parse("isa"))
    rule_group.members.add(bad_reg, Name("V0"))
    spec = _Spec(SPEC_ROOT, Path.parse("isa"))
    with pytest.raises(LoadError, match="has width rule VEC"):
        rule_group.check_members(spec)
