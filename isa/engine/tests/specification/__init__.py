"""Unit tests for `Isa`, `ExtensionContract`, `assemble_unit_kinds`, augments, and visibility (D4, D5, D7)."""

from __future__ import annotations

from pathlib import Path as FsPath
from textwrap import dedent

import pytest

from bedrock.control_register import ControlRegister
from bedrock.declaration.error import LoadError
from bedrock.declaration.path import Path
from bedrock.instruction import Instruction
from bedrock.register.group import RegisterGroup
from bedrock.role import Role
from bedrock.specification import Isa, load_isa
from bedrock.value_table import ValueTable

SPEC_ROOT = FsPath(__file__).resolve().parents[4]


def _write_yaml(root: FsPath, rel: str, content: str) -> None:
    target = root / rel
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(dedent(content).lstrip("\n"), encoding="utf-8")


def _seed_minimal_isa(root: FsPath) -> None:
    _write_yaml(
        root,
        "isa/base.yaml",
        """
        name: BASE
        description: Minimal base ISA.
        word: isa/SIZE#Q
        """,
    )
    _write_yaml(
        root,
        "isa/size.yaml",
        """
        identifier: SIZE
        name: size
        sizes:
          B: {title: Byte, bytes: 1}
          Q: {title: Quadword, bytes: 8}
        sets:
          SIZE_Q:
            - {value: 0, size: isa/SIZE#Q}
        """,
    )
    _write_yaml(
        root,
        "isa/opcode_space.yaml",
        """
        identifier: OPCODE_SPACE
        name: opcode space
        default_event: isa/event/classes/EXCEPTION/INVALID_OPCODE
        reserved_value_event: isa/event/classes/EXCEPTION/INVALID_OPCODE
        unavailable_event: isa/event/classes/EXCEPTION/INVALID_OPCODE
        operand_relation_event: isa/event/classes/EXCEPTION/INVALID_OPCODE
        truncated_event: isa/event/classes/EXCEPTION/INVALID_OPCODE
        length: {field: L, base: 3, invalid: [15]}
        class_bits: 8
        spaces:
          EXTRASHORT:
            description: 1-byte space.
            framing: "0"
            bits: 7
          MEDIUM:
            description: 3-byte space.
            framing: "11LLLL"
            bits: 18
            classes: [{start: 0, end: 239}]
        """,
    )
    _write_yaml(
        root, "isa/condition_code.yaml", "name: CONDITION_CODE\nrows:\n  - {value: 0, name: EQ, description: Equal.}\n"
    )
    _write_yaml(
        root,
        "isa/memory_order.yaml",
        "name: MEMORY_ORDER\nrows:\n  - {value: 0, name: RELAXED, description: Relaxed.}\n",
    )
    _write_yaml(root, "isa/cpuid/classes/class.yaml", "- extension\n")
    _write_yaml(root, "isa/cpuid/classes/extension/class.yaml", "name: EXTENSION\nvalue: 1\ndescription: Extensions.\n")
    _write_yaml(root, "isa/cpuid/classes/extension/leaves/leaf.yaml", "- dir\n")
    _write_yaml(
        root, "isa/cpuid/classes/extension/leaves/dir/leaf.yaml", "name: DIR\nleaf: 0\ndescription: Feature bits.\n"
    )
    _write_yaml(root, "isa/cpuid/classes/extension/leaves/dir/indices/index.yaml", "- feat\n")
    _write_yaml(
        root,
        "isa/cpuid/classes/extension/leaves/dir/indices/feat/index.yaml",
        """
        name: FEAT
        index: 1
        description: Feature predicates.
        layout: "______________________________________________________________BA"
        fields:
          A: {name: EXT_A, kind: predicate, description: Extension A.}
          B: {name: EXT_B, kind: predicate, description: Extension B.}
        """,
    )
    _write_yaml(root, "isa/registers/register.yaml", "- special\n- segment\n- state\n")
    _write_yaml(
        root, "isa/registers/special/group.yaml", "name: SPECIAL\ndescription: Special.\nwidth: 64\nencoded: false\n"
    )
    _write_yaml(root, "isa/registers/special/register.yaml", "- pc\n- sp\n")
    _write_yaml(
        root,
        "isa/registers/special/pc/register.yaml",
        "name: PC\ndescription: PC.\nrole: program_counter\nreset: {warm: 0, cold: 0}\n",
    )
    _write_yaml(
        root,
        "isa/registers/special/sp/register.yaml",
        "name: SP\ndescription: SP.\nrole: stack_pointer\nreset: {warm: 0, cold: 0}\n",
    )
    _write_yaml(
        root, "isa/registers/segment/group.yaml", "name: SEGMENT\ndescription: Segment.\nwidth: 64\nencoded: false\n"
    )
    _write_yaml(root, "isa/registers/segment/register.yaml", "- cs\n- ss\n- ds\n")
    _write_yaml(
        root,
        "isa/registers/segment/cs/register.yaml",
        "name: CS\ndescription: CS.\nrole: code_segment\nreset: {warm: 0, cold: 0}\n",
    )
    _write_yaml(
        root,
        "isa/registers/segment/ss/register.yaml",
        "name: SS\ndescription: SS.\nrole: stack_segment\nreset: {warm: 0, cold: 0}\n",
    )
    _write_yaml(
        root,
        "isa/registers/segment/ds/register.yaml",
        "name: DS\ndescription: DS.\nrole: data_segment\nreset: {warm: 0, cold: 0}\n",
    )
    _write_yaml(root, "isa/registers/state/group.yaml", "name: STATE\ndescription: State.\nwidth: 64\nencoded: false\n")
    _write_yaml(root, "isa/registers/state/register.yaml", "- flags\n")
    _write_yaml(
        root,
        "isa/registers/state/flags/register.yaml",
        """
        name: FLAGS
        description: Flags.
        role: flags
        layout: "_______________________________________________________________Z"
        fields:
          Z: {name: Z, description: Zero.}
        """,
    )
    _write_yaml(root, "isa/control_registers/control_register.yaml", "- uinfo\n")
    _write_yaml(
        root,
        "isa/control_registers/uinfo/control_register.yaml",
        """
        name: UINFO
        selector: 1
        access: read_only
        description: Info register.
        reset: {warm: 0, cold: 0}
        layout: "_______________________________________________________________B"
        fields:
          B: {name: BASE_BIT, description: Base bit.}
        """,
    )
    _write_yaml(
        root,
        "isa/event/frame.yaml",
        """
        identifier: FRAME
        name: event frame
        description: Event frame.
        align: 8
        slots:
          - name: FRAME_CONTROL
            description: Header control word.
            layout: "____________________________________________________TTTTZZZZZZZZ"
            fields:
              T: {name: FRAME_TYPE, kind: frame_type, description: Payload type.}
              Z: {name: FRAME_SIZE, kind: frame_size, description: Frame size.}
          - name: EVENT_INFO
            description: Event code slot.
            layout: "________________________________CCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCC"
            fields:
              C: {name: EVENT_CODE, kind: event_code, description: Code.}
        """,
    )
    _write_yaml(root, "isa/event/frame_types/frame_type.yaml", "- basic\n")
    _write_yaml(
        root,
        "isa/event/frame_types/basic/frame_type.yaml",
        "name: BASIC\ncode: 0\ndescription: Basic frame.\npayload_slots: []\n",
    )
    _write_yaml(root, "isa/event/classes/class.yaml", "- exception\n")
    _write_yaml(
        root,
        "isa/event/classes/exception/class.yaml",
        "name: EXCEPTION\nvalue: 0\nselector_policy: fixed\ndescription: Exceptions.\n",
    )
    _write_yaml(root, "isa/event/classes/exception/event.yaml", "- invalid_opcode\n")
    _write_yaml(
        root,
        "isa/event/classes/exception/invalid_opcode/event.yaml",
        """
        name: INVALID_OPCODE
        selector: 1
        frame_type: isa/event/frame_types/BASIC
        error_code: null
        saved_pc: instruction
        description: Invalid opcode.
        """,
    )
    _write_yaml(
        root,
        "isa/ea/ea.yaml",
        """
        name: EA
        description: Minimal EA profile.
        compact_bits: 7
        default_event: isa/event/classes/EXCEPTION/INVALID_OPCODE
        update: {base: scale, index: one}
        """,
    )
    _write_yaml(root, "isa/ea/forms/form.yaml", "- abs\n")
    _write_yaml(
        root,
        "isa/ea/forms/abs/form.yaml",
        """
        name: ABS
        title: Absolute
        kind: memory
        role: absolute
        description: Absolute address.
        fields:
          d: {name: size, kind: size, table: isa/SIZE#SIZE_Q}
        variants:
          - {encoding: "00000dd"}
        address: {}
        """,
    )
    _write_yaml(
        root,
        "isa/instructions/words.yaml",
        """
        identifier: INSTRUCTION_WORDS
        name: instruction words
        description: Words.
        not_affected: "Not affected."
        flag_effects:
          zero: {symbol: "0", meaning: "writes 0"}
          one: {symbol: "1", meaning: "writes 1"}
          unchanged: {symbol: "-", meaning: "unchanged"}
          accrued: {symbol: "+", meaning: "accrued"}
          computed: {symbol: "*", meaning: "computed"}
          copied: {symbol: "=", meaning: "copied"}
        """,
    )
    _write_yaml(root, "isa/instructions/instruction.yaml", "- nop\n")
    _write_yaml(
        root,
        "isa/instructions/nop/instruction.yaml",
        """
        name: NOP
        title: No Operation
        description: Does nothing.
        privilege: unprivileged
        flags: {write: {Z: unchanged}}
        forms:
          - opcode_space: isa/OPCODE_SPACE#EXTRASHORT
            variants:
              - {encoding: "0000000"}
            syntax_order: []
        """,
    )


def test_real_base_isa_loads_and_computes_derived_properties() -> None:
    isa = load_isa(SPEC_ROOT, include_extensions=False)

    assert isa.word_bits == 64
    assert isa.word_bytes == 8
    assert isa.address_bits == 64
    assert isa.slot_bytes == 8
    assert isa.payload_align == 16
    assert isa.by_role(Role.FLAGS).identity == "FLAGS"
    assert isa.by_role(Role.ABSOLUTE).identity == "ABS"
    assert len(isa.flags_readers()) > 0
    assert len(isa.flags_writers()) > 0
    assert len(isa.field_index_entities()) > 0


def test_synthetic_extension_contract_mixin_and_augments(tmp_path: FsPath) -> None:
    _seed_minimal_isa(tmp_path)
    _write_yaml(tmp_path, "isa/extensions/extension.yaml", "- exta\n")
    _write_yaml(
        tmp_path,
        "isa/extensions/exta/extension.yaml",
        """
        name: EXTA
        description: Synthetic extension A.
        availability: isa/cpuid/classes/EXTENSION/DIR/FEAT#EXT_A
        """,
    )
    (tmp_path / "isa/extensions/exta/engine/bedrock/exta").mkdir(parents=True, exist_ok=True)
    _write_yaml(
        tmp_path,
        "isa/extensions/exta/engine/bedrock/exta/extension.py",
        """
        from pydantic import BaseModel

        from bedrock.instruction import Instruction
        from bedrock.specification.extension import ExtensionContract


        class ExtraTagMixin(BaseModel):
            ext_tag: str


        EXTENSION = ExtensionContract(mixins={Instruction: ExtraTagMixin})
        """,
    )
    _write_yaml(tmp_path, "isa/extensions/exta/registers/register.yaml", "- state\n")
    _write_yaml(
        tmp_path, "isa/extensions/exta/registers/state/group.yaml", "name: STATE\naugments: isa/registers/STATE\n"
    )
    _write_yaml(tmp_path, "isa/extensions/exta/registers/state/register.yaml", "- extra_state\n")
    _write_yaml(
        tmp_path,
        "isa/extensions/exta/registers/state/extra_state/register.yaml",
        "name: EXTRA_STATE\ndescription: Added state register.\nreset: {warm: 0, cold: 0}\n",
    )
    _write_yaml(tmp_path, "isa/extensions/exta/control_registers/control_register.yaml", "- uinfo\n")
    _write_yaml(
        tmp_path,
        "isa/extensions/exta/control_registers/uinfo/control_register.yaml",
        """
        name: UINFO
        augments: isa/control_registers/UINFO
        layout: "______________________________________________________________E_"
        fields:
          E: {name: EXT_BIT, description: Augmented control bit.}
        """,
    )
    _write_yaml(tmp_path, "isa/extensions/exta/instructions/instruction.yaml", "- extop\n")
    _write_yaml(
        tmp_path,
        "isa/extensions/exta/instructions/extop/instruction.yaml",
        """
        name: EXTOP
        title: Ext Op
        description: Tagged op.
        privilege: unprivileged
        ext_tag: custom
        flags: {write: {Z: unchanged}}
        forms:
          - opcode_space: isa/OPCODE_SPACE#EXTRASHORT
            variants:
              - {encoding: "0000001"}
            syntax_order: []
        """,
    )

    isa = load_isa(tmp_path, include_extensions=True)
    nop = isa.require(Path.parse("isa/instructions/NOP"), Instruction)
    extop = isa.require(Path.parse("isa/extensions/EXTA/instructions/EXTOP"), Instruction)
    assert not hasattr(nop, "ext_tag")
    assert extop.model_dump()["ext_tag"] == "custom"

    state_group = isa.require(Path.parse("isa/registers/STATE"), RegisterGroup)
    assert "EXTRA_STATE" in {reg.identity for reg in state_group.members.elements}
    uinfo = isa.require(Path.parse("isa/control_registers/UINFO"), ControlRegister)
    assert uinfo.layout is not None and "EXT_BIT" in {fld.identity for fld in uinfo.layout.fields.elements}


def test_specification_rejects_visibility_violation_and_opcode_collision(tmp_path: FsPath) -> None:
    _seed_minimal_isa(tmp_path)
    _write_yaml(tmp_path, "isa/extensions/extension.yaml", "- exta\n- extb\n")
    _write_yaml(
        tmp_path,
        "isa/extensions/exta/extension.yaml",
        "name: EXTA\ndescription: A.\navailability: isa/cpuid/classes/EXTENSION/DIR/FEAT#EXT_A\n",
    )
    _write_yaml(
        tmp_path,
        "isa/extensions/extb/extension.yaml",
        "name: EXTB\ndescription: B.\navailability: isa/cpuid/classes/EXTENSION/DIR/FEAT#EXT_B\n",
    )
    _write_yaml(tmp_path, "isa/extensions/extb/registers/register.yaml", "- bgrp\n")
    _write_yaml(
        tmp_path,
        "isa/extensions/extb/registers/bgrp/group.yaml",
        "name: BGRP\ndescription: B regs.\nwidth: 64\nencoded: true\n",
    )
    _write_yaml(tmp_path, "isa/extensions/extb/registers/bgrp/register.yaml", "- b0\n")
    _write_yaml(
        tmp_path,
        "isa/extensions/extb/registers/bgrp/b0/register.yaml",
        "name: B0\nencoding: 0\ndescription: B reg.\nreset: {warm: 0, cold: 0}\n",
    )
    _write_yaml(tmp_path, "isa/extensions/exta/instructions/instruction.yaml", "- op_a\n")
    _write_yaml(
        tmp_path,
        "isa/extensions/exta/instructions/op_a/instruction.yaml",
        """
        name: OP_A
        title: Op A
        description: Uses EXTB register without depending on EXTB.
        privilege: unprivileged
        implicit:
          b0: {kind: register, register: isa/extensions/EXTB/registers/BGRP/B0}
        flags: {write: {Z: unchanged}}
        forms:
          - opcode_space: isa/OPCODE_SPACE#EXTRASHORT
            variants:
              - {encoding: "0000010"}
            syntax_order: []
        """,
    )
    with pytest.raises(LoadError, match="cannot reference"):
        load_isa(tmp_path, include_extensions=True)

    # Now add depends on extb, but give extb a colliding opcode encoding
    _write_yaml(
        tmp_path,
        "isa/extensions/exta/extension.yaml",
        """
        name: EXTA
        description: A.
        depends: [isa/extensions/EXTB]
        availability: isa/cpuid/classes/EXTENSION/DIR/FEAT#EXT_A
        """,
    )
    _write_yaml(tmp_path, "isa/extensions/extb/instructions/instruction.yaml", "- op_b\n")
    _write_yaml(
        tmp_path,
        "isa/extensions/extb/instructions/op_b/instruction.yaml",
        """
        name: OP_B
        title: Op B
        description: Collides with OP_A.
        privilege: unprivileged
        flags: {write: {Z: unchanged}}
        forms:
          - opcode_space: isa/OPCODE_SPACE#EXTRASHORT
            variants:
              - {encoding: "0000010"}
            syntax_order: []
        """,
    )
    with pytest.raises(LoadError, match="overlaps"):
        load_isa(tmp_path, include_extensions=True)


def test_a_unit_holds_no_declaration_for_the_field_index(isa_spec: Isa) -> None:
    # The field index names the declaration that holds an owner. CONDITION_CODE in the base unit has none, and so
    # FLOAT_CONDITION, which sits in the FP unit the same way, has none either.
    for path in ("isa/CONDITION_CODE", "isa/extensions/FP/FLOAT_CONDITION"):
        assert isa_spec.entity_holder(isa_spec.require(Path.parse(path), ValueTable)) is None
