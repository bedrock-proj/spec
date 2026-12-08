use std::fs;
use std::path::Path;

use bedrock_assembly::failure::Failure;
use bedrock_assembly::failure::kind::Kind;
use bedrock_assembly::node::node::Node;
use bedrock_assembly::tree::tree::Tree;
use bedrock_declaration::Context;
use bedrock_declaration::augment::element::Element;
use bedrock_declaration::failure::failures::Failures;
use bedrock_declaration::reference::id::Id;
use bedrock_declaration::reference::path::Path as ReferencePath;
use bedrock_declaration::set::Set;
use bedrock_declaration::table::any_field::AnyField;
use bedrock_isa::declaration::extension::Extension as ExtensionDeclaration;
use bedrock_isa::declaration::instruction::form::field::Field;
use bedrock_isa::declaration::instruction::form::fixed::Fixed;
use bedrock_isa::declaration::module::Module as ModuleDeclaration;
use bedrock_isa::declaration::record::{Record as RecordDeclaration, SlotLiteral};
use bedrock_isa::declaration::register::Register as RegisterDeclaration;
use bedrock_isa::declaration::size::any_size::AnySize;

mod fixture;

fn base(root: &Path) -> ModuleDeclaration {
    Context::read_root(&root.join("isa")).expect("the base reads")
}

/// The failures of `Tree::of` on the specification below `root`: those of pass 2, the first
/// stage that fails in these tests.
fn failures(root: &Path) -> Failures<Failure> {
    let mut base = base(root);
    let mut modules = fixture::Modules::read(root);
    let Err(failures) = Tree::of(&mut base, modules.additions(&[])) else {
        panic!("the tree fails");
    };
    failures
}

/// The one failure in `file` below `root`; it fails when there are none or several.
fn only_in<'f>(failures: &'f Failures<Failure>, root: &Path, file: &str) -> &'f Failure {
    let found: Vec<_> = failures
        .failures()
        .iter()
        .filter(|failure| {
            failure
                .place()
                .as_ref()
                .is_some_and(|place| Path::new(place.source().name()) == root.join(file))
        })
        .collect();
    assert_eq!(found.len(), 1, "{failures:#?}");
    found[0]
}

/// Asserts that `failure` is at the first `text` in `file` below `root`.
fn assert_at(failure: &Failure, root: &Path, file: &str, text: &str) {
    let source = fs::read_to_string(root.join(file)).expect("the file reads");
    let place = failure.place().as_ref().expect("a place");
    assert_eq!(Path::new(place.source().name()), root.join(file));
    assert_eq!(
        place.span().offset(),
        source.find(text).expect("the text written")
    );
}

#[test]
fn paths_and_names_under_a_base_are_filled() {
    let root = Path::new(env!("CARGO_MANIFEST_DIR")).join("../..");
    let mut base = base(&root);
    let mut modules = fixture::Modules::read(&root);
    // The tree fills every reference of the specification.
    let tree = match Tree::of(&mut base, modules.additions(&[])) {
        Ok(tree) => tree,
        Err(failures) => panic!("{failures:#?}"),
    };
    let expected = tree
        .assembled()
        .find::<dyn AnyField>("isa/size#SIZE_BWLQ")
        .expect("SIZE_BWLQ");
    drop(tree);
    // The first form of INCF: `z: {kind: table, table: !ref isa/size#SIZE_BWLQ}`.
    let Some(Element::Item(incf)) = base
        .instructions()
        .items()
        .iter()
        .find(|(name, _, _)| name == "INCF")
        .map(|(_, _, element)| element)
    else {
        panic!("INCF");
    };
    let Some(Element::Item(form)) = incf.forms().items().first() else {
        panic!("the first form of INCF");
    };
    let Some(Element::Item(Field::Table(field))) = form
        .fields()
        .as_ref()
        .and_then(|fields| fields.items().first())
        .map(|(_, element)| element)
    else {
        panic!("the first field of the form, a table field");
    };
    assert_eq!(field.table().target(), Some(expected));
}

/// What an extension declares is the extension's, though found under `isa` (0043, 0092).
#[test]
fn a_base_file_cannot_see_an_extension() {
    let root = fixture::specification();
    let file = "isa/instructions/JMP/instruction.yaml";
    let written = "!ref isa/registers/FLOAT";
    fixture::replaced(root.path(), file, "!ref isa/registers/GENERAL", written);
    let failures = failures(root.path());
    let failure = only_in(&failures, root.path(), file);
    assert_eq!(failure.kind(), &Kind::OutOfScope);
    assert_at(failure, root.path(), file, written);
}

#[test]
fn a_base_file_cannot_see_an_extension_s_member() {
    let root = fixture::specification();
    let file = "isa/instructions/EXTSQ/instruction.yaml";
    // FP's size H, a member of the size table both modules declare.
    let written = "!ref isa/size#H";
    fixture::replaced(root.path(), file, "!ref isa/size#L", written);
    let failures = failures(root.path());
    let failure = only_in(&failures, root.path(), file);
    assert_eq!(failure.kind(), &Kind::OutOfScope);
    assert_at(failure, root.path(), file, written);
}

#[test]
fn an_extension_cannot_see_a_module_it_does_not_depend_on() {
    let root = fixture::specification();
    // WAIT depends on nothing; FLOAT is FP's.
    let file = "isa/extensions/WAIT/instructions/WAIT/instruction.yaml";
    let written = "!ref isa/registers/FLOAT";
    fixture::replaced(root.path(), file, "!ref isa/registers/GENERAL", written);
    let failures = failures(root.path());
    let failure = only_in(&failures, root.path(), file);
    assert_eq!(failure.kind(), &Kind::OutOfScope);
    assert_at(failure, root.path(), file, written);
}

#[test]
fn a_template_s_wrong_reference_fails_once() {
    let root = fixture::specification();
    // `GS{n}` gives the five registers GS0 to GS4.
    let file = "isa/registers/SEGMENT/GS{n}/register.yaml";
    let written = "!ref isa/data_formats/NOTHING";
    fixture::replaced(root.path(), file, "!ref isa/data_formats/SEGMENT", written);
    let failures = failures(root.path());
    let failure = only_in(&failures, root.path(), file);
    assert_eq!(failure.kind(), &Kind::NoTarget);
    assert_at(failure, root.path(), file, written);
}

#[test]
fn a_reference_to_an_added_register_is_filled() {
    let root = Path::new(env!("CARGO_MANIFEST_DIR")).join("../..");
    let mut base = base(&root);
    let mut modules = fixture::Modules::read(&root);
    let tree = match Tree::of(&mut base, modules.additions(&[])) {
        Ok(tree) => tree,
        Err(failures) => panic!("{failures:#?}"),
    };
    let expected = tree
        .assembled()
        .find::<RegisterDeclaration>("isa/registers/HIDDEN/FP_STATE_MODIFIED")
        .expect("the register FP adds to HIDDEN");
    drop(tree);
    // WRFSTATUS's `fp_state_modified: {kind: register, register: !ref
    // isa/registers/HIDDEN/FP_STATE_MODIFIED}`, the register FP adds to the base's HIDDEN.
    let Some(Element::Item(wrfstatus)) = modules
        .fp()
        .instructions()
        .items()
        .iter()
        .find(|(name, _, _)| name == "WRFSTATUS")
        .map(|(_, _, element)| element)
    else {
        panic!("WRFSTATUS");
    };
    let Some(Element::Item(implicit)) = wrfstatus
        .implicit()
        .as_ref()
        .and_then(|implicit| {
            implicit
                .items()
                .iter()
                .find(|(name, _)| name.text() == "fp_state_modified")
        })
        .map(|(_, element)| element)
    else {
        panic!("the implicit register fp_state_modified");
    };
    let Some(RegisterDeclaration::Reference(reference)) = implicit.register() else {
        panic!("a reference to a register");
    };
    assert_eq!(reference.target(), Some(expected));
}

#[test]
fn a_reference_to_another_kind_fails() {
    let root = fixture::specification();
    let file = "isa/instructions/MOV/instruction.yaml";
    let written = "size: !ref isa/opcode_space#SHORT";
    fixture::replaced(root.path(), file, "size: !ref isa/size#Q", written);
    let failures = failures(root.path());
    let failure = only_in(&failures, root.path(), file);
    assert_eq!(failure.kind(), &Kind::WrongKind);
    assert_at(failure, root.path(), file, "!ref isa/opcode_space#SHORT");
}

#[test]
fn a_name_under_a_collection_is_its_child() {
    let root = Path::new(env!("CARGO_MANIFEST_DIR")).join("../..");
    let mut base = base(&root);
    let mut modules = fixture::Modules::read(&root);
    let tree = match Tree::of(&mut base, modules.additions(&[])) {
        Ok(tree) => tree,
        Err(failures) => panic!("{failures:#?}"),
    };
    let expected = tree
        .assembled()
        .find::<RegisterDeclaration>("isa/registers/GENERAL/R0")
        .expect("R0");
    drop(tree);
    // USER's first slot: `registers: {collection: !ref isa/registers/GENERAL, range: {start: R0,
    // end: R15}}`.
    let Some(Element::Item(RecordDeclaration::Literal(user))) = base
        .state_records()
        .items()
        .iter()
        .find(|(name, _, _)| name == "USER")
        .map(|(_, _, element)| element)
    else {
        panic!("the state record USER");
    };
    let Some(Element::Item(bedrock_isa::declaration::record::Slot::Literal(
        SlotLiteral::Registers(slot),
    ))) = user.slots().items().first()
    else {
        panic!("the first slot of USER, a slot of registers");
    };
    let Set::Range(range) = slot.registers() else {
        panic!("a range of registers");
    };
    let RegisterDeclaration::Reference(start) = range.start() else {
        panic!("a name of a register");
    };
    assert_eq!(start.target(), Some(expected));
}

#[test]
fn a_fixed_size_names_a_size_of_any_module() {
    let root = Path::new(env!("CARGO_MANIFEST_DIR")).join("../..");
    let mut base = base(&root);
    let mut modules = fixture::Modules::read(&root);
    let tree = match Tree::of(&mut base, modules.additions(&[])) {
        Ok(tree) => tree,
        Err(failures) => panic!("{failures:#?}"),
    };
    let expected = tree
        .assembled()
        .find::<dyn AnySize>("isa/size#H")
        .expect("FP's size H");
    drop(tree);
    // FCVTS's first fixed size: `fixed: [{operand: size, size: !ref isa/size#H}]`.
    let Some(Element::Item(fcvts)) = modules
        .fp()
        .instructions()
        .items()
        .iter()
        .find(|(name, _, _)| name == "FCVTS")
        .map(|(_, _, element)| element)
    else {
        panic!("FCVTS");
    };
    let Some(Element::Item(Fixed::Size(fixed))) = fcvts
        .forms()
        .items()
        .iter()
        .find_map(|form| match form {
            Element::Item(form) => form.fixed().as_ref(),
            Element::Addition(_) => None,
        })
        .and_then(|fixed| fixed.items().first())
    else {
        panic!("the first fixed size of FCVTS");
    };
    assert_eq!(fixed.size().target(), Some(expected));
}

#[test]
fn depends_names_extension_nodes() {
    let root = Path::new(env!("CARGO_MANIFEST_DIR")).join("../..");
    let mut base = base(&root);
    let mut modules = fixture::Modules::read(&root);
    let tree = match Tree::of(&mut base, modules.additions(&[])) {
        Ok(tree) => tree,
        Err(failures) => panic!("{failures:#?}"),
    };
    let extensions: Vec<(String, Id<ExtensionDeclaration>)> = tree
        .assembled()
        .extensions()
        .iter()
        .map(|extension| {
            let path = extension.path().text().to_owned();
            let id = tree
                .assembled()
                .find::<ExtensionDeclaration>(&path)
                .expect("an extension node");
            (path, id)
        })
        .collect();
    drop(tree);
    // FPTRANSA depends on FP; VECTORFP on FP and VECTOR. Each `extension.yaml` is an item of the
    // base's list, resolved from the base, which sees the extension nodes (0043).
    let mut depends = Vec::new();
    for (_, _, element) in base.extensions().items() {
        if let Element::Item(ExtensionDeclaration::Literal(extension)) = element
            && let Some(Set::List(sets, _)) = extension.depends()
        {
            for set in sets {
                if let Set::Item(reference) = set {
                    depends.push(reference);
                }
            }
        }
    }
    assert_eq!(depends.len(), 3);
    for reference in depends {
        let ReferencePath::Absolute(path) = reference.path() else {
            panic!("a full path");
        };
        let expected = extensions
            .iter()
            .find(|(extension, _)| extension == path)
            .map(|&(_, id)| id);
        assert_eq!(reference.target(), expected, "{path}");
        assert!(expected.is_some(), "{path}");
    }
}
