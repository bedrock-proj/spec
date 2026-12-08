use std::fs;
use std::path::{Path, PathBuf};

use bedrock_assembly::failure::kind::Kind as AssemblyKind;

use bedrock_assembly::node::member::Member;
use bedrock_assembly::node::node::Node;
use bedrock_assembly::tree::assembled::Assembled;
use bedrock_assembly::tree::lookup::Lookup;
use bedrock_declaration::Context;
use bedrock_declaration::failure::kind::Kind;
use bedrock_declaration::layout::enumerated_value::EnumeratedValue;
use bedrock_declaration::set::range::Range;
use bedrock_declaration::table::entry::Entry;
use bedrock_declaration::table::field::Field as TableField;
use bedrock_declaration::value::integer::Integer;
use bedrock_isa::declaration::control_registers::ControlRegisters as ControlRegistersDeclaration;
use bedrock_isa::declaration::cpuid::class::leaf::index::Index as IndexDeclaration;
use bedrock_isa::declaration::ea::profile::any_profile::AnyProfile;
use bedrock_isa::declaration::ea::profile::form::any_form::AnyForm;
use bedrock_isa::declaration::instruction::any_instruction::AnyInstruction;
use bedrock_isa::declaration::instruction::operand::width::Width;
use bedrock_isa::declaration::module::Module as ModuleDeclaration;
use bedrock_isa::declaration::opcode_space::space::Space;
use bedrock_isa::declaration::record::Record as RecordDeclaration;
use bedrock_isa::declaration::register::Register as RegisterDeclaration;
use bedrock_isa::declaration::size::Size;

mod fixture;

/// The path of the specification.
fn root() -> PathBuf {
    Path::new(env!("CARGO_MANIFEST_DIR")).join("../..")
}

/// The base module of the specification.
fn base() -> ModuleDeclaration {
    Context::read_root(&root().join("isa")).expect("the base reads")
}

#[test]
fn the_base_builds_every_node() {
    let base = base();
    let mut modules = fixture::Modules::read(&root());
    let assembled = match Assembled::of(&base, modules.additions(&[])) {
        Ok(assembled) => assembled,
        Err(failures) => panic!("{failures:#?}"),
    };
    for path in [
        "isa/registers/GENERAL/R0",
        "isa/registers/GENERAL/R3",
        "isa/registers/GENERAL/R15",
        "isa/control_registers/PTCR",
    ] {
        assert!(
            assembled.find::<RegisterDeclaration>(path).is_some(),
            "{path}"
        );
    }
    assert!(
        assembled
            .find::<RegisterDeclaration>("isa/registers/GENERAL/R{n}")
            .is_none()
    );
    assert!(
        assembled
            .find::<RegisterDeclaration>("isa/registers/GENERAL/R16")
            .is_none()
    );
    assert!(
        assembled
            .find::<Range<Integer>>("isa/registers/GENERAL/R3#n")
            .is_some()
    );
    assert!(
        assembled
            .find::<RecordDeclaration>("isa/event/frame")
            .is_some()
    );
    assert!(
        assembled
            .find::<IndexDeclaration>("isa/cpuid/BASE/INSTRUCTIONS/FEATURES")
            .is_some()
    );
    assert!(assembled.find::<dyn AnyProfile>("isa/ea/EA").is_some());
    assert!(assembled.find::<dyn AnyForm>("isa/ea/EA/IMM").is_some());
    assert!(
        assembled
            .find::<dyn AnyInstruction>("isa/instructions/JMP")
            .is_some()
    );
}

#[test]
fn the_control_register_list_is_a_node() {
    let base = base();
    let mut modules = fixture::Modules::read(&root());
    let Ok(assembled) = Assembled::of(&base, modules.additions(&[])) else {
        panic!("the specification assembles");
    };
    let id = assembled
        .find::<ControlRegistersDeclaration>("isa/control_registers")
        .expect("the list of control registers");
    let list = Lookup::<ControlRegistersDeclaration>::paths(assembled.target_paths()).found(id);
    assert!(list.declaration().fields().items().contains_key("selector"));
    assert!(
        assembled
            .find::<TableField<RegisterDeclaration>>("isa/control_registers#selector")
            .is_some()
    );
}

#[test]
fn control_registers_are_children_of_the_list() {
    let base = base();
    let mut modules = fixture::Modules::read(&root());
    let Ok(assembled) = Assembled::of(&base, modules.additions(&[])) else {
        panic!("the specification assembles");
    };
    let list = Lookup::<ControlRegistersDeclaration>::paths(assembled.target_paths()).found(
        assembled
            .find::<ControlRegistersDeclaration>("isa/control_registers")
            .expect("the list of control registers"),
    );
    let register = Lookup::<RegisterDeclaration>::paths(assembled.target_paths()).found(
        assembled
            .find::<RegisterDeclaration>("isa/control_registers/PTCR")
            .expect("a control register"),
    );
    assert_eq!(register.path().text(), list.path().child("PTCR"));
}

#[test]
fn members_are_found_after_a_hash() {
    let base = base();
    let mut modules = fixture::Modules::read(&root());
    let Ok(assembled) = Assembled::of(&base, modules.additions(&[])) else {
        panic!("the specification assembles");
    };
    assert!(assembled.find::<Size>("isa/size#Q").is_some());
    assert!(assembled.find::<dyn Width>("isa/size#Q").is_some());
    assert!(assembled.find::<dyn Entry>("isa/size#Q").is_some());
    assert!(assembled.find::<Space>("isa/opcode_space#SHORT").is_some());
    let value = assembled
        .find::<EnumeratedValue>("isa/control_registers/PTCR#TT.LA45")
        .expect("a value of a layout field");
    let member: &Member<'_, EnumeratedValue> =
        Lookup::<EnumeratedValue>::paths(assembled.target_paths()).found(value);
    assert_eq!(member.holder().text(), "isa/control_registers/PTCR");
}

/// Step 2 reads a list's names once each, so a group's path is never repeated in the base: a
/// node path is repeated only when an extension adds to a base item (0043).
#[test]
fn a_group_repeating_a_base_register_path_fails() {
    let root = fixture::specification();
    fixture::replaced(
        root.path(),
        "isa/registers/register.yaml",
        "- GENERAL\n",
        "- GENERAL\n- GENERAL\n",
    );
    let failures = Context::read_root::<ModuleDeclaration>(&root.path().join("isa"))
        .expect_err("a name listed twice");
    let repeated: Vec<_> = failures
        .failures()
        .iter()
        .filter(|failure| matches!(failure.kind(), Kind::Repeated(name) if name == "GENERAL"))
        .collect();
    assert_eq!(repeated.len(), 1, "{failures:#?}");
    let place = repeated[0].place().as_ref().expect("a place");
    assert!(
        place
            .source()
            .name()
            .ends_with("isa/registers/register.yaml"),
        "{}",
        place.source().name()
    );
}

/// A register listed by itself whose path the template `R{n}` gives too: the path repeats at the
/// name the list writes for it.
#[test]
fn a_repeated_path_fails_at_the_name_that_repeats_it() {
    let root = fixture::specification();
    fixture::replaced(
        root.path(),
        "isa/registers/GENERAL/register.yaml",
        "- R{n}\n",
        "- R{n}\n- R3\n",
    );
    let file = root.path().join("isa/registers/GENERAL/R3/register.yaml");
    fs::create_dir_all(file.parent().expect("a directory")).expect("the directory is made");
    fs::write(&file, "description: \"R3.\"\nencoding_base: {Rn: 0b0011}\n")
        .expect("the file is written");
    let base: ModuleDeclaration =
        Context::read_root(&root.path().join("isa")).expect("the base reads");
    let mut modules = fixture::Modules::read(root.path());
    let Err(failures) = Assembled::of(&base, modules.additions(&[])) else {
        panic!("R3 is declared twice");
    };
    let repeated: Vec<_> = failures
        .failures()
        .iter()
        .filter(|failure| {
            matches!(
                failure.kind(),
                AssemblyKind::Repeated(path) if path == "isa/registers/GENERAL/R3"
            )
        })
        .collect();
    assert_eq!(repeated.len(), 1, "{failures:#?}");
    let place = repeated[0].place().as_ref().expect("a place");
    let list = root.path().join("isa/registers/GENERAL/register.yaml");
    let text = fs::read_to_string(&list).expect("the list reads");
    assert_eq!(Path::new(place.source().name()), list);
    assert_eq!(place.span().offset(), text.find("R3").expect("the name"));
    assert_eq!(place.span().len(), 2);
}
