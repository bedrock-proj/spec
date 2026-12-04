"""Verify every consumer template has a matching relative-path model module."""

from __future__ import annotations

from pathlib import Path

from ruamel.yaml import YAML

SPEC_ROOT = Path(__file__).resolve().parents[3]
_EXCLUDED_TEMPLATES = {"main.tex.j2", "example.tex.j2", "project.sail_project.j2"}
_TEMPLATE_SUFFIXES = (".tex.j2", ".td.j2", ".sail.j2")

TEMPORARY_DISABLED_BY_AREA: dict[str, tuple[str, ...]] = {
    "5.2_latex": ("engine/bedrock/generator/templates/document.tex.j2",),
    "5.8_isa_document": (
        "isa/engine/bedrock/document/templates/bit_diagram.tex.j2",
        "isa/engine/bedrock/document/templates/code_range.tex.j2",
        "isa/engine/bedrock/document/templates/condition_codes.tex.j2",
        "isa/engine/bedrock/document/templates/control_register_format.tex.j2",
        "isa/engine/bedrock/document/templates/cpuid_classes.tex.j2",
        "isa/engine/bedrock/document/templates/cpuid_directory.tex.j2",
        "isa/engine/bedrock/document/templates/cpuid_leaf.tex.j2",
        "isa/engine/bedrock/document/templates/ea_compact.tex.j2",
        "isa/engine/bedrock/document/templates/ea_descriptors.tex.j2",
        "isa/engine/bedrock/document/templates/ea_flow.tex.j2",
        "isa/engine/bedrock/document/templates/ea_forms.tex.j2",
        "isa/engine/bedrock/document/templates/ea_rows.tex.j2",
        "isa/engine/bedrock/document/templates/ea_unused.tex.j2",
        "isa/engine/bedrock/document/templates/encoding_diagrams.tex.j2",
        "isa/engine/bedrock/document/templates/encoding_headers.tex.j2",
        "isa/engine/bedrock/document/templates/encoding_lengths.tex.j2",
        "isa/engine/bedrock/document/templates/encoding_record.tex.j2",
        "isa/engine/bedrock/document/templates/encoding_spaces.tex.j2",
        "isa/engine/bedrock/document/templates/event_classes.tex.j2",
        "isa/engine/bedrock/document/templates/event_error_code.tex.j2",
        "isa/engine/bedrock/document/templates/event_frame.tex.j2",
        "isa/engine/bedrock/document/templates/event_frame_types.tex.j2",
        "isa/engine/bedrock/document/templates/events.tex.j2",
        "isa/engine/bedrock/document/templates/extensions.tex.j2",
        "isa/engine/bedrock/document/templates/field_index.tex.j2",
        "isa/engine/bedrock/document/templates/flag_block.tex.j2",
        "isa/engine/bedrock/document/templates/instruction.tex.j2",
        "isa/engine/bedrock/document/templates/instruction_list.tex.j2",
        "isa/engine/bedrock/document/templates/instruction_summary.tex.j2",
        "isa/engine/bedrock/document/templates/integer_formats.tex.j2",
        "isa/engine/bedrock/document/templates/integer_ranges.tex.j2",
        "isa/engine/bedrock/document/templates/layout.tex.j2",
        "isa/engine/bedrock/document/templates/memory_orders.tex.j2",
        "isa/engine/bedrock/document/templates/page_table_descriptors.tex.j2",
        "isa/engine/bedrock/document/templates/page_table_formats.tex.j2",
        "isa/engine/bedrock/document/templates/page_table_levels.tex.j2",
        "isa/engine/bedrock/document/templates/page_table_walks.tex.j2",
        "isa/engine/bedrock/document/templates/register.tex.j2",
        "isa/engine/bedrock/document/templates/register_format.tex.j2",
        "isa/engine/bedrock/document/templates/register_group.tex.j2",
        "isa/engine/bedrock/document/templates/selectors.tex.j2",
        "isa/engine/bedrock/document/templates/size_subfields.tex.j2",
        "isa/engine/bedrock/document/templates/sizes.tex.j2",
        "isa/engine/bedrock/document/templates/stack_accesses.tex.j2",
        "isa/engine/bedrock/document/templates/stack_records.tex.j2",
        "isa/engine/bedrock/document/templates/state_record.tex.j2",
        "isa/engine/bedrock/document/templates/state_record_transfers.tex.j2",
        "isa/engine/bedrock/document/templates/terms.tex.j2",
        "isa/engine/bedrock/document/templates/trigger_slot.tex.j2",
    ),
    "5.10_extension_consumers": (
        "isa/extensions/fp/engine/bedrock/fp/templates/float_conditions.tex.j2",
        "isa/extensions/fp/engine/bedrock/fp/templates/float_constants.tex.j2",
        "isa/extensions/fp/engine/bedrock/fp/templates/float_format_fields.tex.j2",
        "isa/extensions/fp/engine/bedrock/fp/templates/float_formats.tex.j2",
        "isa/extensions/fp/engine/bedrock/fp/templates/float_special_values.tex.j2",
        "isa/extensions/fptransa/engine/bedrock/fptransa/templates/accuracy_contract.tex.j2",
        "isa/extensions/fptransa/engine/bedrock/fptransa/templates/accuracy_contracts.tex.j2",
    ),
    "5.11_elf": (
        "elf/engine/bedrock/elf/document/templates/code_model_details.tex.j2",
        "elf/engine/bedrock/elf/document/templates/code_models.tex.j2",
        "elf/engine/bedrock/elf/document/templates/dwarf_numbers.tex.j2",
        "elf/engine/bedrock/elf/document/templates/elf_values.tex.j2",
        "elf/engine/bedrock/elf/document/templates/entry_point.tex.j2",
        "elf/engine/bedrock/elf/document/templates/entry_state.tex.j2",
        "elf/engine/bedrock/elf/document/templates/got_relaxation.tex.j2",
        "elf/engine/bedrock/elf/document/templates/plt.tex.j2",
        "elf/engine/bedrock/elf/document/templates/property_bits.tex.j2",
        "elf/engine/bedrock/elf/document/templates/property_types.tex.j2",
        "elf/engine/bedrock/elf/document/templates/property_values.tex.j2",
        "elf/engine/bedrock/elf/document/templates/relocation_types.tex.j2",
        "elf/engine/bedrock/elf/document/templates/relocation_use.tex.j2",
        "elf/engine/bedrock/elf/document/templates/relocation_vocabulary.tex.j2",
        "elf/engine/bedrock/elf/document/templates/section_flags.tex.j2",
        "elf/engine/bedrock/elf/document/templates/segment_permissions.tex.j2",
        "elf/engine/bedrock/elf/document/templates/slots.tex.j2",
        "elf/engine/bedrock/elf/document/templates/tls_models.tex.j2",
        "elf/engine/bedrock/elf/document/templates/tls_relaxation.tex.j2",
    ),
    "5.12_c_abi": (
        "c/abi/engine/bedrock/c_abi/document/templates/abbreviations.tex.j2",
        "c/abi/engine/bedrock/c_abi/document/templates/call_relocations.tex.j2",
        "c/abi/engine/bedrock/c_abi/document/templates/callee_entry.tex.j2",
        "c/abi/engine/bedrock/c_abi/document/templates/data_model.tex.j2",
        "c/abi/engine/bedrock/c_abi/document/templates/helpers.tex.j2",
        "c/abi/engine/bedrock/c_abi/document/templates/listing.tex.j2",
        "c/abi/engine/bedrock/c_abi/document/templates/lowerings.tex.j2",
        "c/abi/engine/bedrock/c_abi/document/templates/memory_orders.tex.j2",
        "c/abi/engine/bedrock/c_abi/document/templates/preservation.tex.j2",
        "c/abi/engine/bedrock/c_abi/document/templates/returns.tex.j2",
    ),
}


def _extension_names() -> list[str]:
    listing = YAML(typ="safe").load(SPEC_ROOT / "isa/extensions/extension.yaml")
    assert isinstance(listing, list)
    return [
        str(ext)
        for ext in listing
        if (SPEC_ROOT / "isa/extensions" / str(ext) / "engine").is_dir()
    ]


def _consumer_roots() -> list[tuple[Path, list[Path]]]:
    core_model = SPEC_ROOT / "engine/bedrock"
    isa_model = SPEC_ROOT / "isa/engine/bedrock"
    elf_model = SPEC_ROOT / "elf/engine/bedrock/elf"
    c_abi_model = SPEC_ROOT / "c/abi/engine/bedrock/c_abi"

    ext_names = _extension_names()
    ext_models = [SPEC_ROOT / "isa/extensions" / ext / "engine/bedrock" / ext for ext in ext_names]

    mappings: list[tuple[Path, list[Path]]] = [
        (SPEC_ROOT / "isa/engine/bedrock/document", [isa_model, core_model]),
        (SPEC_ROOT / "isa/engine/bedrock/tablegen", [isa_model, core_model]),
        (SPEC_ROOT / "isa/engine/bedrock/sail", [isa_model, core_model]),
        (SPEC_ROOT / "elf/engine/bedrock/elf/document", [elf_model, isa_model, core_model]),
        (SPEC_ROOT / "c/abi/engine/bedrock/c_abi/document", [c_abi_model, elf_model, isa_model, core_model]),
    ]
    for ext_model in ext_models:
        allowed = [ext_model, *ext_models, isa_model, core_model]
        for consumer in ("document", "tablegen", "sail"):
            mappings.append((ext_model / consumer, allowed))
        mappings.append((ext_model / "templates", allowed))
    return mappings


def _stem_relative_path(rel_template: Path) -> Path | None:
    name = rel_template.as_posix()
    for suffix in _TEMPLATE_SUFFIXES:
        if name.endswith(suffix):
            return Path(name.removesuffix(suffix))
    return None


def _has_model_module(model_roots: list[Path], stem: Path) -> bool:
    for root in model_roots:
        if (root / f"{stem.as_posix()}.py").is_file() or (root / stem / "__init__.py").is_file():
            return True
    return False


def test_every_template_has_matching_model_module() -> None:
    ignored = {item for items in TEMPORARY_DISABLED_BY_AREA.values() for item in items}
    mappings = _consumer_roots()
    search_roots = [
        SPEC_ROOT / "engine/bedrock",
        SPEC_ROOT / "isa/engine/bedrock",
        *[SPEC_ROOT / "isa/extensions" / ext / "engine/bedrock" for ext in _extension_names()],
        SPEC_ROOT / "elf/engine/bedrock",
        SPEC_ROOT / "c/abi/engine/bedrock",
    ]

    missing: list[str] = []
    for search_root in search_roots:
        for template in sorted(search_root.rglob("*.j2")):
            rel_repo = template.relative_to(SPEC_ROOT).as_posix()
            if rel_repo in ignored or template.name in _EXCLUDED_TEMPLATES:
                continue
            matched_root: tuple[Path, list[Path]] | None = None
            for consumer_root, model_roots in mappings:
                if template.is_relative_to(consumer_root):
                    matched_root = (consumer_root, model_roots)
                    break
            if matched_root is None:
                missing.append(f"{rel_repo} (outside consumer root)")
                continue
            consumer_root, model_roots = matched_root
            stem = _stem_relative_path(template.relative_to(consumer_root))
            if stem is None or not _has_model_module(model_roots, stem):
                missing.append(rel_repo)

    assert not missing, f"Templates without matching relative-path model module: {missing}"
