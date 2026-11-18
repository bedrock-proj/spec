"""Loading EA profiles. Expected values come from manual Table 6-1 and section 6.3."""

from __future__ import annotations

from typing import Any

import pytest
from conftest import SPEC, Tree

from bedrock.errors import LoadError


def test_base_profile_follows_table_6_1(spec: Any) -> None:
    profile = spec.registry.get("isa/EA")
    encodings = sorted(
        variant.encoding.text for form in profile.forms if hasattr(form, "variants") for variant in form.variants
    )
    assert len(encodings) == 30
    gprdisp = spec.registry.get("isa/EA/GPRDISP")
    assert [(v.encoding.text, v.payload.bits, v.payload.signed) for v in gprdisp.variants] == [
        ("001rrrr", 8, True),
        ("010rrrr", 16, True),
        ("011rrrr", 32, True),
        ("100rrrr", 64, False),
    ]
    assert gprdisp.address.base.field == "r" and gprdisp.fields.label("r").group.get().path == "isa/registers/GENERAL"
    assert spec.registry.get("isa/EA/SPDISP").address.base.target.get().name == "SP"
    ext = spec.registry.get("isa/EA/BASEPOSTINC")
    assert ext.encoding.width == 8 and ext.address.base.update == "post_inc" and ext.encoding.run("b").width == 4
    escape = spec.registry.get("isa/EA/EXT")
    assert [(v.encoding.text, v.descriptor_bytes) for v in escape.variants][4:6] == [("1110100", 1), ("1111000", 2)]

    extended = [form for form in profile.forms if form.bit_patterns()[0].width >= 8]
    assert len(extended) == 18 and sum(form.encoding.width == 16 for form in extended) == 14
    segindex = spec.registry.get("isa/EA/SEGIDXPOSTINC")
    assert segindex.fields.label("s").group.get().path == "isa/registers/SEGMENT"
    assert segindex.address.index.update == "post_inc" and segindex.encoding.run("i").lsb == 0

    dst = spec.registry.get("isa/instructions/ADD").forms[4].fields.label("e")
    assert dst.profile.get() is profile and dst.exclude[0].get().name == "IMM"


@pytest.fixture
def tree(make_tree: Any) -> Tree:
    return make_tree(instructions=["add"])


def test_compact_encodings_do_not_overlap(tree: Tree) -> None:
    tree.write(
        "isa/ea/forms/sp/form.yaml",
        'name: SP\ntitle: t\nkind: memory\ndescription: t\naddress: {}\nvariants:\n  - {encoding: "1010000"}\n',
    )
    with pytest.raises(LoadError, match="EaCompactPattern\\[isa/EA\\]"):
        tree.load()


def test_compact_encoding_is_seven_bits(tree: Tree) -> None:
    tree.write(
        "isa/ea/forms/sp/form.yaml",
        'name: SP\ntitle: t\nkind: memory\ndescription: t\naddress: {}\nvariants:\n  - {encoding: "101100"}\n',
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


def test_every_ea_operand_states_access(tree: Tree) -> None:
    path = "isa/instructions/add/instruction.yaml"
    body = (SPEC / path).read_text().replace("role: value, access: read_write", "role: address", 1)
    tree.write(path, body)
    with pytest.raises(LoadError, match="access\n  Field required"):
        tree.load()


def test_fea_and_vea_follow_sections_6_1_1_and_6_1_2(spec: Any) -> None:
    def encodings(path: str) -> set[str]:
        profile = spec.registry.get(path)
        return {v.encoding.text for form in profile.all_forms if hasattr(form, "variants") for v in form.variants}

    base, fea, vea = (
        encodings("isa/EA"),
        encodings("isa/extensions/FP/FEA"),
        encodings("isa/extensions/VECTOR/VEA"),
    )
    assert base - fea == {"1011000", "1011100", "1011101"}
    assert base - vea == {"1011000", "1011100", "1011101", "1011110", "1011111"}
    immsf, immdf = spec.registry.get("isa/extensions/FP/FEA/IMM").variants
    assert (immsf.payload.bits, immsf.payload.format, immdf.payload.format) == (32, "binary32", "binary64")
    vea_ext = [
        f.name for f in spec.registry.get("isa/extensions/VECTOR/VEA").all_forms if f.bit_patterns()[0].width >= 8
    ]
    assert len(vea_ext) == 16 and "SEGBASE" not in vea_ext and "SEGZERO" not in vea_ext


def test_float_immediate_is_an_fp_form_kind(tree: Tree) -> None:
    body = (SPEC / "isa/extensions/fp/ea/forms/imm/form.yaml").read_text()
    tree.write("isa/ea/forms/imm/form.yaml", body)
    with pytest.raises(LoadError, match="an EA form of BASE has kind"):
        tree.load()


def test_float_payload_bits_match_the_format(tree: Tree) -> None:
    path = "isa/extensions/fp/ea/forms/imm/form.yaml"
    body = (SPEC / path).read_text().replace("{bits: 32, format: binary32}", "{bits: 16, format: binary32}")
    tree.write(path, body)
    with pytest.raises(LoadError, match="binary32 is 32 bits, not 16"):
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
    with pytest.raises(LoadError, match="1011000"):
        tree.load()


def test_float_immediate_is_not_a_vector_form_kind(tree: Tree) -> None:
    body = (SPEC / "isa/extensions/fp/ea/forms/imm/form.yaml").read_text()
    tree.write("isa/extensions/vector/ea/forms/imm/form.yaml", body)
    tree.append("isa/extensions/vector/ea/forms/form.yaml", "imm")
    with pytest.raises(LoadError, match="an EA form of VECTOR has kind"):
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
