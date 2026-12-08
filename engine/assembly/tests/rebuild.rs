//! A tree borrows its declarations as `&mut` only while it is built, and empties every reference
//! before it fills them, so the same declarations build a tree again (0046).

use std::path::Path;

use bedrock_assembly::failure::Failure;
use bedrock_assembly::tree::tree::Tree;
use bedrock_declaration::Context;
use bedrock_declaration::augment::element::Element;
use bedrock_declaration::failure::failures::Failures;
use bedrock_declaration::reference::Reference;
use bedrock_declaration::table::any_field::AnyField;
use bedrock_isa::declaration::instruction::form::field::Field;
use bedrock_isa::declaration::module::Module as ModuleDeclaration;

mod fixture;

fn base(root: &Path) -> ModuleDeclaration {
    Context::read_root(&root.join("isa")).expect("the base reads")
}

/// The table of the first field of INCF's first form,
/// `z: {kind: table, table: !ref isa/size#SIZE_BWLQ}`.
fn incf_table(base: &ModuleDeclaration) -> &Reference<dyn AnyField> {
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
    field.table()
}

#[test]
fn a_tree_is_built_again_from_the_same_declarations() {
    let root = Path::new(env!("CARGO_MANIFEST_DIR")).join("../..");
    let mut base = base(&root);
    let mut modules = fixture::Modules::read(&root);
    for _ in 0..2 {
        let tree = match Tree::of(&mut base, modules.additions(&[])) {
            Ok(tree) => tree,
            Err(failures) => panic!("{failures:#?}"),
        };
        let expected = tree
            .assembled()
            .find::<dyn AnyField>("isa/size#SIZE_BWLQ")
            .expect("SIZE_BWLQ");
        drop(tree);
        assert_eq!(incf_table(&base).target(), Some(expected));
    }
}

/// What each failure is and where: its kind, file and offset.
fn described(failures: &Failures<Failure>) -> Vec<String> {
    failures
        .failures()
        .iter()
        .map(|failure| {
            let place = failure.place().as_ref().expect("a place");
            format!(
                "{:?} {} {}",
                failure.kind(),
                place.source().name(),
                place.span().offset()
            )
        })
        .collect()
}

#[test]
fn a_failed_build_can_be_retried() {
    let root = fixture::specification();
    // An unknown flag letter fails when names resolve, after pass 2 filled the references.
    fixture::replaced(
        root.path(),
        "isa/instructions/CMP/instruction.yaml",
        "Z: computed",
        "Q: computed",
    );
    let mut base = base(root.path());
    let mut modules = fixture::Modules::read(root.path());
    let Err(first) = Tree::of(&mut base, modules.additions(&[])) else {
        panic!("the tree fails");
    };
    let Err(second) = Tree::of(&mut base, modules.additions(&[])) else {
        panic!("the tree fails again");
    };
    assert!(!first.failures().is_empty());
    assert_eq!(described(&first), described(&second));
}
