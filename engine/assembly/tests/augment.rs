use std::fs;
use std::path::Path;

use bedrock_assembly::failure::kind::Kind;
use bedrock_assembly::module::Module;
use bedrock_assembly::node::node::Node;
use bedrock_assembly::tree::assembled::Assembled;
use bedrock_assembly::tree::lookup::Lookup;
use bedrock_declaration::Context;
use bedrock_declaration::layout::bit_layout::BitLayout as BitLayoutDeclaration;
use bedrock_declaration::layout::layout_field::LayoutField;
use bedrock_declaration::table::any_field::AnyField;
use bedrock_declaration::table::field::Field as TableField;
use bedrock_declaration::value::bit_pattern::bit::Bit;
use bedrock_isa::declaration::module::Module as ModuleDeclaration;
use bedrock_isa::declaration::record::layout_slot::Kind as SlotKind;
use bedrock_isa::declaration::register::Register as RegisterDeclaration;

mod fixture;

fn base(root: &Path) -> ModuleDeclaration {
    Context::read_root(&root.join("isa")).expect("the base reads")
}

/// The module of the extension whose node is at `path`: its place in the module order. The node
/// itself is the base's (0043).
fn extension_module(assembled: &Assembled<'_>, path: &str) -> Module {
    let number = assembled
        .extensions()
        .iter()
        .position(|extension| extension.path().text() == path)
        .unwrap_or_else(|| panic!("{path}"));
    Module::Extension(number)
}

#[test]
fn an_extension_adds_registers_to_a_base_group() {
    let root = Path::new(env!("CARGO_MANIFEST_DIR")).join("../..");
    let base = base(&root);
    let mut modules = fixture::Modules::read(&root);
    let Ok(assembled) = Assembled::of(&base, modules.additions(&[])) else {
        panic!("the specification assembles");
    };
    // `FP_STATE_MODIFIED` is listed in `isa/extensions/FP/registers/HIDDEN/register.yaml`.
    let id = assembled
        .find::<RegisterDeclaration>("isa/registers/HIDDEN/FP_STATE_MODIFIED")
        .expect("the register FP adds to HIDDEN");
    let register = Lookup::<RegisterDeclaration>::paths(assembled.target_paths()).found(id);
    assert_eq!(
        register.module(),
        extension_module(&assembled, "isa/extensions/FP")
    );
    // An extension's declarations are found under `isa`, as the base's are (0092).
    assert!(
        assembled
            .find::<RegisterDeclaration>("isa/extensions/FP/registers/HIDDEN/FP_STATE_MODIFIED")
            .is_none()
    );
}

#[test]
fn cfi_adds_a_field_to_frame_control() {
    let root = Path::new(env!("CARGO_MANIFEST_DIR")).join("../..");
    let base = base(&root);
    let mut modules = fixture::Modules::read(&root);
    let Ok(assembled) = Assembled::of(&base, modules.additions(&[])) else {
        panic!("the specification assembles");
    };
    // The joined layout of a slot is at the slot's path.
    let id = assembled
        .find::<BitLayoutDeclaration<SlotKind>>("isa/event/frame#FRAME_CONTROL")
        .expect("the layout of FRAME_CONTROL");
    let layout =
        Lookup::<BitLayoutDeclaration<SlotKind>>::paths(assembled.target_paths()).found(id);
    // The base leaves bit 50 `_`; CFI writes `L` there.
    let pattern = layout.pattern();
    assert_eq!(pattern.len(), 64);
    assert!(
        matches!(pattern[50], Bit::Letter(letter) if *letter.character() == 'L'),
        "{:?}",
        pattern[50]
    );
    assert!(
        matches!(pattern[51], Bit::Letter(letter) if *letter.character() == 'D'),
        "{:?}",
        pattern[51]
    );
    assert!(
        layout
            .fields()
            .iter()
            .any(|&(name, _)| name == "SAVED_LANDING_PENDING")
    );
    assert!(layout.fields().iter().any(|&(name, _)| name == "STATUS"));
    // The field CFI adds is a member of the frame, as the base's fields are.
    assert!(
        assembled
            .find::<LayoutField<SlotKind>>("isa/event/frame#FRAME_CONTROL.SAVED_LANDING_PENDING")
            .is_some()
    );
}

#[test]
fn cfi_adds_a_field_to_uinfo() {
    let root = Path::new(env!("CARGO_MANIFEST_DIR")).join("../..");
    let base = base(&root);
    let mut modules = fixture::Modules::read(&root);
    let Ok(assembled) = Assembled::of(&base, modules.additions(&[])) else {
        panic!("the specification assembles");
    };
    let cfi = extension_module(&assembled, "isa/extensions/CFI");
    // The joined layout of a register is at the register's path.
    let id = assembled
        .find::<BitLayoutDeclaration>("isa/control_registers/UINFO")
        .expect("the layout of UINFO");
    let layout = Lookup::<BitLayoutDeclaration>::paths(assembled.target_paths()).found(id);
    // The base leaves bit 31 `_`; CFI writes `L` there. Bit 32 is the base's `E`.
    let pattern = layout.pattern();
    assert_eq!(pattern.len(), 64);
    assert!(
        matches!(pattern[31], Bit::Letter(letter) if *letter.character() == 'L'),
        "{:?}",
        pattern[31]
    );
    assert!(
        matches!(pattern[32], Bit::Letter(letter) if *letter.character() == 'E'),
        "{:?}",
        pattern[32]
    );
    let names: Vec<&str> = layout.fields().iter().map(|&(name, _)| name).collect();
    assert_eq!(names, ["EVENT_CODE", "SAVED_LANDING_PENDING"]);
    // The field CFI adds is a member of UINFO, from CFI.
    let id = assembled
        .find::<LayoutField>("isa/control_registers/UINFO#SAVED_LANDING_PENDING")
        .expect("the field CFI adds to UINFO");
    let field = Lookup::<LayoutField>::paths(assembled.target_paths()).found(id);
    assert_eq!(field.holder().text(), "isa/control_registers/UINFO");
    assert_eq!(field.module(), cfi);
    let id = assembled
        .find::<LayoutField>("isa/control_registers/UINFO#EVENT_CODE")
        .expect("the base's field of UINFO");
    let field = Lookup::<LayoutField>::paths(assembled.target_paths()).found(id);
    assert_eq!(field.module(), Module::Base);
}

#[test]
fn an_addition_letter_on_a_written_bit_fails() {
    let root = fixture::specification();
    let file = "isa/extensions/CFI/control_registers/UINFO/register.yaml";
    // Bit 32, where the base writes `E`.
    fixture::replaced(
        root.path(),
        file,
        "_______________________________L________________________________",
        "________________________________L_______________________________",
    );
    let text = fs::read_to_string(root.path().join(file)).expect("the file reads");
    let offset = text.find('L').expect("the letter written");
    let base = base(root.path());
    let mut modules = fixture::Modules::read(root.path());
    let Err(failures) = Assembled::of(&base, modules.additions(&[])) else {
        panic!("an addition writes a letter on a bit the base writes");
    };
    assert_eq!(failures.failures().len(), 1, "{failures:#?}");
    let failure = &failures.failures()[0];
    assert_eq!(
        failure.kind(),
        &Kind::Repeated("isa/control_registers/UINFO".to_owned())
    );
    let place = failure.place().as_ref().expect("a place");
    assert_eq!(Path::new(place.source().name()), root.path().join(file));
    assert_eq!(place.span().offset(), offset);
    assert_eq!(place.span().len(), 1);
}

#[test]
fn a_later_layout_writing_one_fails() {
    let root = fixture::specification();
    let file = "isa/extensions/CFI/event/record.yaml";
    // Bit 49, which the base leaves `_`.
    fixture::replaced(root.path(), file, "_L___", "1L___");
    let text = fs::read_to_string(root.path().join(file)).expect("the file reads");
    let offset = text.find("1L___").expect("the bit written");
    let base = base(root.path());
    let mut modules = fixture::Modules::read(root.path());
    let Err(failures) = Assembled::of(&base, modules.additions(&[])) else {
        panic!("a later module's pattern writes a constant");
    };
    assert_eq!(failures.failures().len(), 1, "{failures:#?}");
    let failure = &failures.failures()[0];
    assert_eq!(failure.kind(), &Kind::PatternConstant);
    let place = failure.place().as_ref().expect("a place");
    assert_eq!(Path::new(place.source().name()), root.path().join(file));
    assert_eq!(place.span().offset(), offset);
    assert_eq!(place.span().len(), 1);
}

/// A register FP lists in `HIDDEN` under a name the base declares there is the same register:
/// the value both write fails at FP's (0092).
#[test]
fn an_added_register_writing_a_value_again_fails() {
    let root = fixture::specification();
    let file = "isa/extensions/FP/registers/HIDDEN/register.yaml";
    // `DFA` is the base's: `isa/registers/HIDDEN/DFA`.
    fixture::replaced(
        root.path(),
        file,
        "- FP_STATE_MODIFIED\n",
        "- FP_STATE_MODIFIED\n- DFA\n",
    );
    let added = root
        .path()
        .join("isa/extensions/FP/registers/HIDDEN/DFA/register.yaml");
    fs::create_dir_all(added.parent().expect("a directory")).expect("the directory is made");
    let written = "description: \"Added again.\"\n";
    fs::write(&added, written).expect("the file is written");
    let base = base(root.path());
    let mut modules = fixture::Modules::read(root.path());
    let Err(failures) = Assembled::of(&base, modules.additions(&[])) else {
        panic!("FP writes the description of a register HIDDEN has");
    };
    assert_eq!(failures.failures().len(), 1, "{failures:#?}");
    let failure = &failures.failures()[0];
    assert_eq!(
        failure.kind(),
        &Kind::Repeated("isa/registers/HIDDEN/DFA".to_owned())
    );
    let place = failure.place().as_ref().expect("a place");
    assert_eq!(Path::new(place.source().name()), added);
    assert_eq!(
        place.span().offset(),
        written.find('"').expect("the description")
    );
}

#[test]
fn an_addition_adds_a_member_to_a_base_group() {
    let root = fixture::specification();
    fixture::replaced(
        root.path(),
        "isa/extensions/FP/registers/HIDDEN/group.yaml",
        "{}\n",
        "fields:\n  - name: HIDDENn\n    bits: 2\n",
    );
    let base = base(root.path());
    let mut modules = fixture::Modules::read(root.path());
    let assembled = match Assembled::of(&base, modules.additions(&[])) {
        Ok(assembled) => assembled,
        Err(failures) => panic!("{failures:#?}"),
    };
    let id = assembled
        .find::<TableField<RegisterDeclaration>>("isa/registers/HIDDEN#HIDDENn")
        .expect("the field FP adds to HIDDEN");
    let field =
        Lookup::<TableField<RegisterDeclaration>>::paths(assembled.target_paths()).found(id);
    assert_eq!(field.holder().text(), "isa/registers/HIDDEN");
    assert_eq!(field.module(), Module::Extension(0));
    assert!(
        assembled
            .find::<dyn AnyField>("isa/registers/HIDDEN#HIDDENn")
            .is_some()
    );
}

/// A field CFI writes under a name the base's `FRAME_CONTROL` layout has is the same field: each
/// value both write fails at CFI's (0092).
#[test]
fn a_field_two_modules_write_fails_at_its_values() {
    let root = fixture::specification();
    let file = "isa/extensions/CFI/event/record.yaml";
    // `STATUS` is a field of the base's FRAME_CONTROL layout.
    fixture::replaced(
        root.path(),
        file,
        "- name: SAVED_LANDING_PENDING",
        "- name: STATUS",
    );
    let text = fs::read_to_string(root.path().join(file)).expect("the file reads");
    let letter = text.find("letter: L").expect("the letter written") + "letter: ".len();
    let base = base(root.path());
    let mut modules = fixture::Modules::read(root.path());
    let Err(failures) = Assembled::of(&base, modules.additions(&[])) else {
        panic!("CFI writes the values of a field FRAME_CONTROL has");
    };
    // Its letter, description and kind.
    assert_eq!(failures.failures().len(), 3, "{failures:#?}");
    for failure in failures.failures() {
        assert_eq!(
            failure.kind(),
            &Kind::Repeated("isa/event/frame#FRAME_CONTROL.STATUS".to_owned())
        );
        let place = failure.place().as_ref().expect("a place");
        assert_eq!(Path::new(place.source().name()), root.path().join(file));
    }
    let place = failures.failures()[0].place().as_ref().expect("a place");
    assert_eq!(place.span().offset(), letter);
    assert_eq!(place.span().len(), 1);
}
