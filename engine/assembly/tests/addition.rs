//! A later module's addition to a table, an EA form or the page table is kept by the node it adds
//! to; its names are resolved from that module and its codes fit the table's fields (0071, 0090).

use std::fs;
use std::path::Path;

use bedrock_assembly::addition::Addition;
use bedrock_assembly::failure::Failure;
use bedrock_assembly::failure::kind::Kind;
use bedrock_assembly::module::Module;
use bedrock_assembly::tree::lookup::Lookup;
use bedrock_assembly::tree::tree::Tree;
use bedrock_declaration::augment::augmentable::Augmentable;
use bedrock_declaration::augment::element::Element;
use bedrock_declaration::failure::failures::Failures;
use bedrock_declaration::set::Set;
use bedrock_declaration::table::Table;
use bedrock_declaration::table::any_table::AnyTable;
use bedrock_declaration::table::entry::Entry;
use bedrock_declaration::table::field::Field as TableField;
use bedrock_declaration::{Context, declaration};
use bedrock_isa::declaration::ea::profile::any_profile::AnyProfile;
use bedrock_isa::declaration::ea::profile::form::any_form::AnyForm;
use bedrock_isa::declaration::ea::profile::form::field::{Field as EaField, FieldLiteral};
use bedrock_isa::declaration::memory::page_table::PageTable;
use bedrock_isa::declaration::module::Module as ModuleDeclaration;
use bedrock_isa::declaration::size::Size;

mod fixture;

/// A module that adds to the base's size table only, read in place of WAIT's.
#[declaration(root)]
pub struct SizeAddition {
    #[child(directory = ".", file = "size.yaml", part = "size")]
    size: <Table<Size> as Augmentable>::Addition,
}

/// A module that adds to the base's page table only, read in place of WAIT's.
#[declaration(root)]
pub struct PageTableModule {
    #[child(directory = "memory", file = "page_table.yaml", part = "page_table")]
    page_table: <PageTable as Augmentable>::Addition,
}

fn written(root: &Path, file: &str, text: &str) {
    let path = root.join(file);
    fs::create_dir_all(path.parent().unwrap()).unwrap();
    fs::write(path, text).unwrap();
}

fn base(root: &Path) -> ModuleDeclaration {
    Context::read_root(&root.join("isa")).expect("the base reads")
}

/// The file in which WAIT adds an entry to the base's size table.
const SIZE_ADDITION: &str = "isa/extensions/WAIT/size.yaml";

/// WAIT's addition of the size `O`, whose `encoding` is `encoding`.
fn size_addition(root: &Path, encoding: &str) -> SizeAddition {
    written(
        root,
        SIZE_ADDITION,
        &format!("table:\n  - name: O\n    title: Octa\n    bytes: 16\n    encoding: {encoding}\n"),
    );
    Context::read_root(&root.join("isa/extensions/WAIT")).expect("the addition reads")
}

/// The failures of `Tree::of` with WAIT's module read as a [`SizeAddition`].
fn size_failures(root: &Path, encoding: &str) -> Failures<Failure> {
    let mut base = base(root);
    let mut modules = fixture::Modules::read(root);
    let mut wait = size_addition(root, encoding);
    let mut additions = modules.additions(&["WAIT"]);
    additions.push(Addition::of("WAIT", &mut wait));
    let Err(failures) = Tree::of(&mut base, additions) else {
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

#[test]
fn a_table_addition_s_field_name_resolves() {
    let root = fixture::specification();
    let mut base = base(root.path());
    let mut modules = fixture::Modules::read(root.path());
    let mut wait = size_addition(root.path(), "{SIZE_LQ: 0b1}");
    let mut additions = modules.additions(&["WAIT"]);
    additions.push(Addition::of("WAIT", &mut wait));
    let tree = match Tree::of(&mut base, additions) {
        Ok(tree) => tree,
        Err(failures) => panic!("{failures:#?}"),
    };
    let assembled = tree.assembled();
    let table = assembled
        .find::<dyn AnyTable>("isa/size")
        .expect("the size table");
    let modules_of: Vec<Module> = Lookup::<dyn AnyTable>::paths(assembled.target_paths())
        .found(table)
        .additions()
        .iter()
        .map(|&(_, module)| module)
        .collect();
    assert_eq!(modules_of.len(), 1);
    assert_ne!(modules_of[0], Module::Base);
    assert!(assembled.find::<dyn Entry>("isa/size#O").is_some());
    let expected = assembled
        .find::<TableField<Size>>("isa/size#SIZE_LQ")
        .expect("SIZE_LQ");
    drop(tree);
    let Some(Element::Item(Size::Literal(octa))) = wait
        .size()
        .table()
        .as_ref()
        .and_then(|table| table.items().first())
        .map(|(_, element)| element)
    else {
        panic!("the size O");
    };
    let Some((TableField::Reference(field), _)) = octa.encoding().entries().first() else {
        panic!("the first field of O's encoding, a name");
    };
    assert_eq!(field.target(), Some(expected));
}

#[test]
fn a_table_addition_s_unknown_field_fails_there() {
    let root = fixture::specification();
    let failures = size_failures(root.path(), "{SIZE_NOPE: 0b1}");
    assert_only_at(
        &failures,
        &Kind::Unresolved,
        root.path(),
        SIZE_ADDITION,
        "SIZE_NOPE",
    );
}

#[test]
fn a_table_addition_s_code_fits_its_field() {
    let root = fixture::specification();
    // `SIZE_BW` has 1 bit.
    let failures = size_failures(root.path(), "{SIZE_BW: 0b11}");
    assert_only_at(
        &failures,
        &Kind::Width { value: 3, bits: 1 },
        root.path(),
        SIZE_ADDITION,
        "0b11",
    );
}

#[test]
fn a_form_addition_is_kept_by_the_form() {
    let root = fixture::specification();
    // FP adds to the base's form GPRDISP a field whose allowed size, H, is FP's.
    fixture::replaced(
        root.path(),
        "isa/extensions/FP/ea/profile.yaml",
        "- FEA",
        "- FEA\n- EA",
    );
    written(root.path(), "isa/extensions/FP/ea/EA/profile.yaml", "{}\n");
    written(
        root.path(),
        "isa/extensions/FP/ea/EA/form.yaml",
        "- GPRDISP\n",
    );
    written(
        root.path(),
        "isa/extensions/FP/ea/EA/GPRDISP/form.yaml",
        "fields:\n  x:\n    name: extra\n    kind: table\n    role: size\n    table: !ref isa/size#SIZE_HSD\n    allowed: [H]\n",
    );
    let mut base = base(root.path());
    let mut modules = fixture::Modules::read(root.path());
    let tree = match Tree::of(&mut base, modules.additions(&[])) {
        Ok(tree) => tree,
        Err(failures) => panic!("{failures:#?}"),
    };
    let assembled = tree.assembled();
    let form = assembled
        .find::<dyn AnyForm>("isa/ea/EA/GPRDISP")
        .expect("the form GPRDISP");
    let added: Vec<Module> = Lookup::<dyn AnyForm>::paths(assembled.target_paths())
        .found(form)
        .additions()
        .iter()
        .map(|&(_, module)| module)
        .collect();
    assert_eq!(added.len(), 1);
    assert_ne!(added[0], Module::Base);
    assert!(assembled.find::<EaField>("isa/ea/EA/GPRDISP#x").is_some());
    assert!(assembled.find::<dyn AnyProfile>("isa/ea/EA").is_some());
    let expected = assembled
        .find::<dyn Entry>("isa/size#H")
        .expect("FP's size H");
    drop(tree);
    let Some(Element::Addition(profile)) = modules
        .fp()
        .ea()
        .items()
        .iter()
        .find(|(name, _, _)| name == "EA")
        .map(|(_, _, element)| element)
    else {
        panic!("FP's addition to EA");
    };
    let Some(Element::Addition(gprdisp)) = profile
        .forms()
        .as_ref()
        .and_then(|forms| forms.items().first())
        .map(|(_, _, element)| element)
    else {
        panic!("FP's addition to GPRDISP");
    };
    let Some(Element::Item(EaField::Literal(FieldLiteral::Table(x)))) = gprdisp
        .fields()
        .as_ref()
        .and_then(|fields| fields.items().first())
        .map(|(_, element)| element)
    else {
        panic!("the field x, a table field");
    };
    let Some(Set::List(allowed, _)) = x.allowed() else {
        panic!("x's allowed sizes");
    };
    let Some(Set::Item(h)) = allowed.first() else {
        panic!("the size H");
    };
    assert_eq!(h.target(), Some(expected));
}

/// The file in which WAIT adds a descriptor to the base's page table.
const PAGE_TABLE_ADDITION: &str = "isa/extensions/WAIT/memory/page_table.yaml";

#[test]
fn a_page_table_addition_s_selector_fits_its_field() {
    let root = fixture::specification();
    // The added descriptor's field of kind `selector`, `T`, has 1 bit.
    written(
        root.path(),
        PAGE_TABLE_ADDITION,
        &format!(
            "descriptors:\n  EXTRA:\n    title: \"extra descriptor\"\n    description: \"A descriptor WAIT adds.\"\n    layout:\n      pattern: \"{}T\"\n      fields:\n        - name: T\n          letter: T\n          kind: selector\n          description: Layout selector.\n    selector: 2\n",
            "_".repeat(63)
        ),
    );
    let mut base = base(root.path());
    let mut modules = fixture::Modules::read(root.path());
    let mut wait: PageTableModule =
        Context::read_root(&root.path().join("isa/extensions/WAIT")).expect("the addition reads");
    let mut additions = modules.additions(&["WAIT"]);
    additions.push(Addition::of("WAIT", &mut wait));
    let Err(failures) = Tree::of(&mut base, additions) else {
        panic!("the tree fails");
    };
    assert_only_at(
        &failures,
        &Kind::Width { value: 2, bits: 1 },
        root.path(),
        PAGE_TABLE_ADDITION,
        "2\n",
    );
}
