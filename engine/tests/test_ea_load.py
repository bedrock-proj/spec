"""Loading EA profiles. Compact values come from decision U-268; the rest from manual section 6.3."""

from __future__ import annotations

from typing import Any

import pytest
from conftest import SPEC, Tree

from bedrock.ea.address import SegmentField
from bedrock.errors import LoadError


def test_base_profile_follows_the_u268_compact_layout(spec: Any) -> None:
    profile = spec.registry.get("isa/EA")
    compact = [form for form in profile.forms if hasattr(form, "variants")]
    assert sum(len(form.variants) for form in compact) == 11
    assert len({encoding.pattern.text for form in compact for encoding in form.encodings()}) == 30
    gprdisp = spec.registry.get("isa/EA/GPRDISP")
    assert [variant.encoding.text for variant in gprdisp.variants] == ["1rrrrdd"]
    assert (
        gprdisp.address.base.field.name == "r" and gprdisp.fields.label("r").group.get().path == "isa/registers/GENERAL"
    )
    assert spec.registry.get("isa/EA/SPDISP").address.base.target.get().name == "SP"
    ext = spec.registry.get("isa/EA/BASEPOSTINC")
    assert ext.encoding.width == 8 and ext.address.base.update == "post_inc" and ext.encoding.run("b").width == 4
    escape = spec.registry.get("isa/EA/EXT")
    assert [(v.encoding.text, v.descriptor_bytes) for v in escape.variants] == [
        ("01100dd", 1),
        ("0110100", 1),
        ("01110dd", 2),
        ("0111100", 2),
    ]

    extended = [form for form in profile.forms if form.bit_patterns()[0].width >= 8]
    assert len(extended) == 18 and sum(form.encoding.width == 16 for form in extended) == 14
    segindex = spec.registry.get("isa/EA/SEGIDXPOSTINC")
    assert segindex.fields.label("s").group.get().path == "isa/registers/SEGMENT"
    assert segindex.address.index.update == "post_inc" and segindex.encoding.run("i").lsb == 0

    dst = spec.registry.get("isa/instructions/ADD").forms[4].fields.label("e")
    assert dst.profile.get() is profile and dst.exclude[0].get().name == "IMM"


def _payloads(form: Any) -> list[tuple[str, int | None, bool | None]]:
    """Each compact encoding of form, its size field at one allowed value: the bits, the payload width and sign."""
    return [
        (e.pattern.text, e.payload.bits, e.payload.signed) if e.payload else (e.pattern.text, None, None)
        for e in form.encodings()
    ]


def test_the_size_field_value_gives_the_payload_size_and_sign(spec: Any) -> None:
    # U-269: 00 is 8 bits, 01 16 bits, 10 32 bits and 11 64 bits; a payload narrower than 64 bits is signed.
    assert _payloads(spec.registry.get("isa/EA/GPRDISP")) == [
        ("1rrrr00", 8, True),
        ("1rrrr01", 16, True),
        ("1rrrr10", 32, True),
        ("1rrrr11", 64, False),
    ]
    assert _payloads(spec.registry.get("isa/EA/IMM"))[3] == ("0011111", 64, False)
    assert _payloads(spec.registry.get("isa/EA/EXT"))[3:6] == [
        ("0110011", 64, False),
        ("0110100", None, None),
        ("0111000", 8, True),
    ]


def test_absolute_takes_only_the_allowed_size_values(spec: Any) -> None:
    assert spec.registry.get("isa/EA/ABS").variants[0].encoding.text == "00110dd"
    assert _payloads(spec.registry.get("isa/EA/ABS")) == [("0011010", 32, True), ("0011011", 64, False)]
    # 0x19, the ABS encoding with the 16-bit size value, has no form.
    taken = {
        value
        for form in spec.registry.get("isa/EA").forms
        if hasattr(form, "variants")
        for encoding in form.encodings()
        for value in encoding.pattern.values_in(6, 0)
    }
    assert 0x18 in taken and 0x19 not in taken and {0x1A, 0x1B} <= taken


@pytest.fixture
def tree(make_tree: Any) -> Tree:
    return make_tree(instructions=["add"])


def test_compact_encodings_do_not_overlap(tree: Tree) -> None:
    tree.write(
        "isa/ea/forms/sp/form.yaml",
        'name: SP\ntitle: t\nkind: memory\ndescription: t\naddress: {}\nvariants:\n  - {encoding: "0010000"}\n',
    )
    with pytest.raises(LoadError, match="EaCompactPattern\\[isa/EA\\]"):
        tree.load()


def test_the_overlap_check_takes_the_allowed_size_values(tree: Tree) -> None:
    # ABS with 00 allowed takes 0x18, the value of SP.
    tree.replace("isa/ea/forms/abs/form.yaml", "allowed: [L, Q]", "allowed: [B, L, Q]")
    with pytest.raises(LoadError, match="EaCompactPattern\\[isa/EA\\]"):
        tree.load()


def test_a_size_field_holds_its_size_set(tree: Tree) -> None:
    tree.replace("isa/ea/forms/gprdisp/form.yaml", '"1rrrrdd"', '"11rrrrd"')
    with pytest.raises(LoadError, match="field d is 1 bits"):
        tree.load()


def test_compact_encoding_is_seven_bits(tree: Tree) -> None:
    tree.write(
        "isa/ea/forms/sp/form.yaml",
        'name: SP\ntitle: t\nkind: memory\ndescription: t\naddress: {}\nvariants:\n  - {encoding: "001100"}\n',
    )
    with pytest.raises(LoadError, match="is not 7 bits"):
        tree.load()


def test_descriptor_length_has_an_ext_encoding(tree: Tree) -> None:
    body = (SPEC / "isa/ea/forms/basepostinc/form.yaml").read_text().replace('"1bbbb100"', '"1bbbb10000000000000000"')
    tree.write("isa/ea/forms/basepostinc/form.yaml", body)
    with pytest.raises(LoadError, match="is not whole bytes"):
        tree.load()


def test_descriptor_bytes_match_an_escape(tree: Tree) -> None:
    body = (SPEC / "isa/ea/forms/basepostinc/form.yaml").read_text().replace('"1bbbb100"', '"1bbbb100' + "0" * 16 + '"')
    tree.write("isa/ea/forms/basepostinc/form.yaml", body)
    with pytest.raises(LoadError, match="followed by 3 descriptor bytes"):
        tree.load()


def test_address_names_existing_fields(tree: Tree) -> None:
    body = (
        (SPEC / "isa/ea/forms/gpr/form.yaml")
        .read_text()
        .replace("{base: {field: r}}", "{base: {field: r}, index: {field: i}}")
    )
    tree.write("isa/ea/forms/gpr/form.yaml", body)
    with pytest.raises(LoadError, match="does not have"):
        tree.load()


def test_absolute_form_has_no_base(tree: Tree) -> None:
    body = (
        (SPEC / "isa/ea/forms/abs/form.yaml")
        .read_text()
        .replace("address: {}", "address: {base: {register: isa/registers/SPECIAL/SP}}")
    )
    tree.write("isa/ea/forms/abs/form.yaml", body)
    with pytest.raises(LoadError, match="absolute form has no base"):
        tree.load()


def test_ea_field_is_the_compact_width(tree: Tree) -> None:
    path = "isa/instructions/add/instruction.yaml"
    body = (SPEC / path).read_text().replace('encoding: "00001zzsssseeeeeee"', 'encoding: "000001zzsssseeeeee"')
    tree.write(path, body)
    with pytest.raises(LoadError, match="field e \\(dst\\) is 6 bits; isa/EA fields are 7"):
        tree.load()


def test_excluded_form_belongs_to_the_profile(tree: Tree) -> None:
    path = "isa/instructions/add/instruction.yaml"
    body = (SPEC / path).read_text().replace("exclude: [isa/EA/IMM]", "exclude: [isa/registers/GENERAL]", 1)
    tree.write(path, body)
    with pytest.raises(LoadError, match="expected EaForm, found RegisterGroup"):
        tree.load()


def test_fea_and_vea_follow_sections_6_1_1_and_6_1_2(spec: Any) -> None:
    def encodings(path: str) -> set[str]:
        profile = spec.registry.get(path)
        return {e.pattern.text for form in profile.all_forms if hasattr(form, "variants") for e in form.encodings()}

    base, fea, vea = (
        encodings("isa/EA"),
        encodings("isa/extensions/FP/FEA"),
        encodings("isa/extensions/VECTOR/VEA"),
    )
    assert base - fea == {"0011000", "0011100", "0011101"}
    assert base - vea == {"0011000", "0011100", "0011101", "0011110", "0011111"}
    immediate = spec.registry.get("isa/extensions/FP/FEA/IMM")
    assert [variant.encoding.text for variant in immediate.variants] == ["00111dd"]
    formats = [(e.pattern.text, e.payload.bits, e.payload.format) for e in immediate.encodings()]
    assert formats == [("0011110", 32, "binary32"), ("0011111", 64, "binary64")]
    vea_ext = [
        f.name for f in spec.registry.get("isa/extensions/VECTOR/VEA").all_forms if f.bit_patterns()[0].width >= 8
    ]
    assert len(vea_ext) == 16 and "SEGBASE" not in vea_ext and "SEGZERO" not in vea_ext


def test_float_immediate_is_an_fp_form_kind(tree: Tree) -> None:
    body = (SPEC / "isa/extensions/fp/ea/forms/imm/form.yaml").read_text()
    tree.write("isa/ea/forms/imm/form.yaml", body)
    with pytest.raises(LoadError, match="BASE EA form kind .float_immediate. is not one of"):
        tree.load()


def test_a_float_immediate_size_has_a_format(tree: Tree) -> None:
    # The sizes of SIZE_BWLQ belong to BASE, which gives a size no floating-point format.
    path = "isa/extensions/fp/ea/forms/imm/form.yaml"
    tree.replace(path, "isa/extensions/FP/SIZE#SIZE_HSD, allowed: [S, D]", "isa/SIZE#SIZE_BWLQ, allowed: [L, Q]")
    with pytest.raises(LoadError, match="has no floating-point format"):
        tree.load()


def test_a_shared_form_is_the_base_form(spec: Any) -> None:
    fea = spec.registry.get("isa/extensions/FP/FEA")
    assert spec.registry.get("isa/EA/GPRDISP") in fea.all_forms
    assert spec.registry.get("isa/extensions/FP/FEA/GPRDISP") is None


def _share(tree: Tree, profile: str, form: str) -> None:
    listing = tree.root / f"isa/extensions/{profile}/ea/ea.yaml"
    listing.write_text(listing.read_text() + f"  - isa/EA/{form}\n")


def test_a_shared_form_takes_compact_values_in_the_sharing_profile(tree: Tree) -> None:
    body = (SPEC / "isa/ea/forms/sp/form.yaml").read_text().replace("name: SP", "name: STACK")
    tree.write("isa/extensions/vector/ea/forms/stack/form.yaml", body)
    tree.append("isa/extensions/vector/ea/forms/form.yaml", "stack")
    _share(tree, "vector", "SP")
    with pytest.raises(LoadError, match="0011000"):
        tree.load()


def test_float_immediate_is_not_a_vector_form_kind(tree: Tree) -> None:
    body = (SPEC / "isa/extensions/fp/ea/forms/imm/form.yaml").read_text()
    tree.write("isa/extensions/vector/ea/forms/imm/form.yaml", body)
    tree.append("isa/extensions/vector/ea/forms/form.yaml", "imm")
    with pytest.raises(LoadError, match="VECTOR EA form kind .float_immediate. is not one of"):
        tree.load()


def test_shared_forms_come_from_one_profile(tree: Tree) -> None:
    tree.write(
        "isa/extensions/fptransa/ea/ea.yaml",
        """\
        name: TEA
        description: t
        compact_bits: 7
        default_event: isa/event/classes/EXCEPTION/INVALID_ADDRESSING_FORM
        update: {base: scale, index: one}
        shared:
          - isa/EA/GPR
          - isa/extensions/FP/FEA/IMM
        """,
    )
    with pytest.raises(LoadError, match="isa/EA/GPR is a form of isa/EA and isa/extensions/FP/FEA/IMM is a form of"):
        tree.load()


@pytest.mark.parametrize(
    ("form", "segment"),
    [
        # A form with a segment field uses the segment register that the field selects.
        ("isa/EA/SEGIDX", "s"),
        # A form whose base is SP uses SS; one whose base is PC uses CS.
        ("isa/EA/SP", "isa/registers/SEGMENT/SS"),
        ("isa/EA/PCDISP", "isa/registers/SEGMENT/CS"),
        # Any other memory form uses DS, an absolute form included.
        ("isa/EA/GPRDISP", "isa/registers/SEGMENT/DS"),
        ("isa/EA/ABS", "isa/registers/SEGMENT/DS"),
    ],
)
def test_a_memory_form_selects_its_segment_register(spec: Any, form: str, segment: str) -> None:
    chosen = spec.registry.get(form).memory_address().segment(spec.registry)
    assert (chosen.field.name if isinstance(chosen, SegmentField) else chosen.register.path) == segment


def test_one_register_has_a_role(tree: Tree) -> None:
    tree.replace("isa/registers/segment/ss/register.yaml", "description:", "role: data_segment\ndescription:")
    with pytest.raises(LoadError, match="one register has role data_segment, not .*DS.*SS"):
        tree.load()
