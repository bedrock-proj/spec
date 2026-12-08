//! The checks of the tree once every reference is filled: every range of names runs forward (D24),
//! a member set names only its group's registers (0043), every field value, list code and
//! selector fits its field (0079, 0085), and the frame's event code is as wide as its format
//! (0085).

use std::fs;
use std::path::Path;

use bedrock_assembly::failure::Failure;
use bedrock_assembly::failure::kind::Kind;
use bedrock_assembly::tree::tree::Tree;
use bedrock_declaration::Context;
use bedrock_declaration::failure::failures::Failures;
use bedrock_isa::declaration::module::Module as ModuleDeclaration;

mod fixture;

/// The failures of `Tree::of` on the specification below `root`.
fn failures(root: &Path) -> Failures<Failure> {
    let mut base: ModuleDeclaration =
        Context::read_root(&root.join("isa")).expect("the base reads");
    let mut modules = fixture::Modules::read(root);
    let Err(failures) = Tree::of(&mut base, modules.additions(&[])) else {
        panic!("the tree fails");
    };
    failures
}

/// Asserts that `failures` is one failure of `kind` at the first `text` in `file` below `root`.
fn assert_only_at(failures: &Failures<Failure>, kind: &Kind, root: &Path, file: &str, text: &str) {
    assert_eq!(failures.failures().len(), 1, "{failures:#?}");
    let failure = &failures.failures()[0];
    assert_eq!(failure.kind(), kind);
    let source = fs::read_to_string(root.join(file)).expect("the file reads");
    let place = failure.place().as_ref().expect("a place");
    assert_eq!(Path::new(place.source().name()), root.join(file));
    assert_eq!(
        place.span().offset(),
        source.find(text).expect("the text written")
    );
}

/// `FP_USER`'s slot of registers, `{collection: FLOAT, range: {start: F0, end: F15}}`.
const FP_USER: &str = "isa/extensions/FP/state_records/FP_USER/record.yaml";
const FP_USER_REGISTERS: &str = "start: F0\n        end: F15";

#[test]
fn a_table_range_runs_forward() {
    let root = fixture::specification();
    // PUNPKLO's size field `z` allows `{start: B, end: L}` of `isa/size`.
    let file = "isa/extensions/VECTOR/instructions/PUNPKLO/instruction.yaml";
    fixture::replaced(
        root.path(),
        file,
        "start: B\n          end: L",
        "start: L\n          end: B",
    );
    let failures = failures(root.path());
    assert_only_at(&failures, &Kind::RangeOrder, root.path(), file, "start: L");
}

#[test]
fn a_register_range_runs_forward() {
    let root = fixture::specification();
    fixture::replaced(
        root.path(),
        FP_USER,
        FP_USER_REGISTERS,
        "start: F15\n        end: F0",
    );
    let failures = failures(root.path());
    assert_only_at(
        &failures,
        &Kind::RangeOrder,
        root.path(),
        FP_USER,
        "start: F15",
    );
}

#[test]
fn a_slot_range_runs_forward() {
    let root = fixture::specification();
    // FP_USER's presence field `F` has `slots: {start: F0, end: F15}`.
    fixture::replaced(
        root.path(),
        FP_USER,
        "start: F0\n            end: F15",
        "start: F15\n            end: F0",
    );
    let failures = failures(root.path());
    assert_only_at(
        &failures,
        &Kind::RangeOrder,
        root.path(),
        FP_USER,
        "start: F15",
    );
}

#[test]
fn a_member_set_names_its_group_s_registers() {
    let root = fixture::specification();
    // R15 is a register of GENERAL, not of FLOAT.
    fixture::replaced(
        root.path(),
        FP_USER,
        FP_USER_REGISTERS,
        "start: F0\n        end: R15",
    );
    let failures = failures(root.path());
    assert_only_at(&failures, &Kind::NoTarget, root.path(), FP_USER, "R15");
}

#[test]
fn a_table_code_fits_its_field() {
    let root = fixture::specification();
    // `SIZE_BWLQ` has 2 bits.
    let file = "isa/size.yaml";
    fixture::replaced(root.path(), file, "SIZE_BWLQ: 0b00", "SIZE_BWLQ: 0b111111");
    let failures = failures(root.path());
    assert_only_at(
        &failures,
        &Kind::Width {
            value: 0b11_1111,
            bits: 2,
        },
        root.path(),
        file,
        "0b111111",
    );
}

#[test]
fn a_selector_fits_sixteen_bits() {
    let root = fixture::specification();
    // `isa/control_registers` declares `selector` with 16 bits.
    let file = "isa/control_registers/PTCR/register.yaml";
    fixture::replaced(
        root.path(),
        file,
        "selector: 0b0000000000000000",
        "selector: 0x10000",
    );
    let failures = failures(root.path());
    assert_only_at(
        &failures,
        &Kind::Width {
            value: 0x1_0000,
            bits: 16,
        },
        root.path(),
        file,
        "0x10000",
    );
}

#[test]
fn an_event_code_fits_its_list_field() {
    let root = fixture::specification();
    // FP adds the event to the base's `EXCEPTION`, whose list names `EVENT_CODE#SELECTOR`, 24 bits.
    let file = "isa/extensions/FP/event/EXCEPTION/FLOATING_POINT_EXCEPTION/event.yaml";
    fixture::replaced(root.path(), file, "selector: 0x60", "selector: 0x1000000");
    let failures = failures(root.path());
    assert_only_at(
        &failures,
        &Kind::Width {
            value: 0x100_0000,
            bits: 24,
        },
        root.path(),
        file,
        "0x1000000",
    );
}

#[test]
fn a_descriptor_selector_fits() {
    let root = fixture::specification();
    // The leaf descriptor's field of kind `selector`, `T`, has 1 bit.
    let file = "isa/memory/page_table.yaml";
    fixture::replaced(
        root.path(),
        file,
        "selector: 0\n  TABLE:",
        "selector: 2\n  TABLE:",
    );
    let failures = failures(root.path());
    assert_only_at(
        &failures,
        &Kind::Width { value: 2, bits: 1 },
        root.path(),
        file,
        "2\n  TABLE:",
    );
}

#[test]
fn the_frame_event_code_is_as_wide_as_its_format() {
    let root = fixture::specification();
    // One letter of `CLASS` less: the format is 31 bits, the frame's field 32.
    fixture::replaced(
        root.path(),
        "isa/data_formats/EVENT_CODE/format.yaml",
        "pattern: \"CCCCCCCCSSSS",
        "pattern: \"CCCCCCCSSSS",
    );
    let failures = failures(root.path());
    assert_only_at(
        &failures,
        &Kind::EventCodeWidth { bits: 31 },
        root.path(),
        "isa/event/record.yaml",
        "name: EVENT_CODE",
    );
}

#[test]
fn an_event_class_number_fits_its_list_field() {
    let root = fixture::specification();
    // The class list names `EVENT_CODE#CLASS`, 8 bits.
    let file = "isa/event/EXCEPTION/class.yaml";
    fixture::replaced(root.path(), file, "value: 0x00", "value: 0x100");
    let failures = failures(root.path());
    assert_only_at(
        &failures,
        &Kind::Width {
            value: 0x100,
            bits: 8,
        },
        root.path(),
        file,
        "0x100",
    );
}

#[test]
fn a_cpuid_class_number_fits_its_list_field() {
    let root = fixture::specification();
    // The CPUID class list names a field of 32 bits.
    let file = "isa/cpuid/BASE/class.yaml";
    fixture::replaced(root.path(), file, "value: 0x00000000", "value: 0x100000000");
    let failures = failures(root.path());
    assert_only_at(
        &failures,
        &Kind::Width {
            value: 0x1_0000_0000,
            bits: 32,
        },
        root.path(),
        file,
        "0x100000000",
    );
}

#[test]
fn a_cpuid_leaf_number_fits_its_list_field() {
    let root = fixture::specification();
    // The leaf list names a field of 16 bits.
    let file = "isa/cpuid/BASE/IDENTITY/leaf.yaml";
    fixture::replaced(root.path(), file, "leaf: 0", "leaf: 0x10000");
    let failures = failures(root.path());
    assert_only_at(
        &failures,
        &Kind::Width {
            value: 0x1_0000,
            bits: 16,
        },
        root.path(),
        file,
        "0x10000",
    );
}

#[test]
fn a_cpuid_index_number_fits_its_list_field() {
    let root = fixture::specification();
    // The index list names a field of 16 bits; the range's end is too wide.
    let file = "isa/cpuid/BASE/IDENTITY/VENDOR_NAME/index.yaml";
    fixture::replaced(
        root.path(),
        file,
        "{start: 3, end: 10}",
        "{start: 3, end: 0x10000}",
    );
    let failures = failures(root.path());
    assert_only_at(
        &failures,
        &Kind::Width {
            value: 0x1_0000,
            bits: 16,
        },
        root.path(),
        file,
        "0x10000",
    );
}

#[test]
fn a_frame_type_code_fits_its_list_field() {
    let root = fixture::specification();
    // The frame type list names `FRAME_TYPE`, 4 bits.
    let file = "isa/event/frame_types/BASIC/frame_type.yaml";
    fixture::replaced(root.path(), file, "code: 0", "code: 16");
    let failures = failures(root.path());
    assert_only_at(
        &failures,
        &Kind::Width { value: 16, bits: 4 },
        root.path(),
        file,
        "16",
    );
}
