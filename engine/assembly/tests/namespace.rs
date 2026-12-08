//! One namespace for every module (0092): a path names what is declared, and the declaration
//! keeps its module.

use std::fs;
use std::path::Path;

use bedrock_assembly::failure::kind::Kind;
use bedrock_assembly::module::Module;
use bedrock_assembly::node::node::Node;
use bedrock_assembly::tree::assembled::Assembled;
use bedrock_assembly::tree::lookup::Lookup;
use bedrock_assembly::tree::tree::Tree;
use bedrock_declaration::Context;
use bedrock_fp::declaration::size::Size as FpSize;
use bedrock_isa::declaration::module::Module as ModuleDeclaration;
use bedrock_isa::declaration::record::Record as RecordDeclaration;
use bedrock_isa::declaration::register::Register as RegisterDeclaration;
use bedrock_isa::declaration::size::Size;
use bedrock_isa::declaration::size::any_size::AnySize;

mod fixture;

fn base(root: &Path) -> ModuleDeclaration {
    Context::read_root(&root.join("isa")).expect("the base reads")
}

/// The module of the extension whose node is at `path`: its place in the module order.
fn extension_module(assembled: &Assembled<'_>, path: &str) -> Module {
    let number = assembled
        .extensions()
        .iter()
        .position(|extension| extension.path().text() == path)
        .unwrap_or_else(|| panic!("{path}"));
    Module::Extension(number)
}

#[test]
fn fflags_names_the_register_fp_adds() {
    let root = Path::new(env!("CARGO_MANIFEST_DIR")).join("../..");
    let mut base = base(&root);
    let mut modules = fixture::Modules::read(&root);
    let tree = match Tree::of(&mut base, modules.additions(&[])) {
        Ok(tree) => tree,
        Err(failures) => panic!("{failures:#?}"),
    };
    let assembled = tree.assembled();
    let id = assembled
        .find::<RegisterDeclaration>("isa/registers/STATE/FFLAGS")
        .expect("the register FP adds to STATE");
    assert_eq!(
        Lookup::<RegisterDeclaration>::paths(assembled.target_paths())
            .found(id)
            .module(),
        extension_module(assembled, "isa/extensions/FP")
    );
    drop(tree);
    // FP's `registers/role.yaml`: `fflags: !ref isa/registers/STATE/FFLAGS`.
    let RegisterDeclaration::Reference(fflags) = modules.fp().register_role().fflags() else {
        panic!("a reference to a register");
    };
    assert_eq!(fflags.target(), Some(id));
}

#[test]
fn fp_sizes_join_the_base_size_table() {
    let root = Path::new(env!("CARGO_MANIFEST_DIR")).join("../..");
    let base = base(&root);
    let mut modules = fixture::Modules::read(&root);
    let assembled = match Assembled::of(&base, modules.additions(&[])) {
        Ok(assembled) => assembled,
        Err(failures) => panic!("{failures:#?}"),
    };
    let fp = extension_module(&assembled, "isa/extensions/FP");
    let h = assembled.find::<FpSize>("isa/size#H").expect("FP's H");
    assert_eq!(
        Lookup::<FpSize>::paths(assembled.target_paths())
            .found(h)
            .module(),
        fp
    );
    let h = assembled
        .find::<dyn AnySize>("isa/size#H")
        .expect("FP's H as a size of any module");
    let h = Lookup::<dyn AnySize>::paths(assembled.target_paths()).found(h);
    assert_eq!(h.module(), fp);
    assert_eq!(h.holder().text(), "isa/size");
    let b = assembled.find::<Size>("isa/size#B").expect("the base's B");
    assert_eq!(
        Lookup::<Size>::paths(assembled.target_paths())
            .found(b)
            .module(),
        Module::Base
    );
}

#[test]
fn a_value_key_two_modules_write_fails() {
    let root = fixture::specification();
    let file = "isa/extensions/FP/registers/HIDDEN/group.yaml";
    // The keys of the base's `HIDDEN` group, written again by FP.
    let written = "title: \"hidden state\"\ndescription: Single-bit architectural state that no instruction names.\nwidth: 1\n";
    fs::write(root.path().join(file), written).expect("the file is written");
    let base = base(root.path());
    let mut modules = fixture::Modules::read(root.path());
    let Err(failures) = Assembled::of(&base, modules.additions(&[])) else {
        panic!("FP writes the values of HIDDEN again");
    };
    assert_eq!(failures.failures().len(), 3, "{failures:#?}");
    for failure in failures.failures() {
        assert_eq!(
            failure.kind(),
            &Kind::Repeated("isa/registers/HIDDEN".to_owned())
        );
        let place = failure.place().as_ref().expect("a place");
        assert_eq!(Path::new(place.source().name()), root.path().join(file));
    }
    // The first is at FP's `title`.
    let place = failures.failures()[0].place().as_ref().expect("a place");
    assert_eq!(
        place.span().offset(),
        written.find("\"hidden state\"").expect("the title")
    );
}

#[test]
fn an_addition_with_no_declaration_fails() {
    let root = fixture::specification();
    fixture::replaced(
        root.path(),
        "isa/extensions/FP/registers/register.yaml",
        "- HIDDEN\n",
        "- HIDDEN\n- NOWHERE\n",
    );
    let file = "isa/extensions/FP/registers/NOWHERE/group.yaml";
    let added = root.path().join(file);
    fs::create_dir_all(added.parent().expect("a directory")).expect("the directory is made");
    fs::write(&added, "{}\n").expect("the file is written");
    let base = base(root.path());
    let mut modules = fixture::Modules::read(root.path());
    let Err(failures) = Assembled::of(&base, modules.additions(&[])) else {
        panic!("FP adds to a group no module declares");
    };
    assert_eq!(failures.failures().len(), 1, "{failures:#?}");
    let failure = &failures.failures()[0];
    assert_eq!(failure.kind(), &Kind::NoTarget);
    let place = failure.place().as_ref().expect("a place");
    assert_eq!(Path::new(place.source().name()), added);
    assert_eq!(place.span().offset(), 0);
}

#[test]
fn renamed_state_records_are_found() {
    let root = Path::new(env!("CARGO_MANIFEST_DIR")).join("../..");
    let base = base(&root);
    let mut modules = fixture::Modules::read(&root);
    let assembled = match Assembled::of(&base, modules.additions(&[])) {
        Ok(assembled) => assembled,
        Err(failures) => panic!("{failures:#?}"),
    };
    for (path, extension) in [
        ("isa/state_records/FP_USER", "isa/extensions/FP"),
        ("isa/state_records/VECTOR_USER", "isa/extensions/VECTOR"),
        ("isa/state_records/CFI_SUPERVISOR", "isa/extensions/CFI"),
    ] {
        let id = assembled
            .find::<RecordDeclaration>(path)
            .unwrap_or_else(|| panic!("{path}"));
        assert_eq!(
            Lookup::<RecordDeclaration>::paths(assembled.target_paths())
                .found(id)
                .module(),
            extension_module(&assembled, extension),
            "{path}"
        );
    }
    let user = assembled
        .find::<RecordDeclaration>("isa/state_records/USER")
        .expect("the base's USER");
    assert_eq!(
        Lookup::<RecordDeclaration>::paths(assembled.target_paths())
            .found(user)
            .module(),
        Module::Base
    );
}

#[test]
fn a_value_three_modules_write_fails_once_for_each_later_module() {
    let root = fixture::specification();
    // The keys of the base's `HIDDEN` group, written again by FP, VECTOR and CFI.
    let written = "title: \"hidden state\"\ndescription: Single-bit architectural state that no instruction names.\nwidth: 1\n";
    let files = [
        "isa/extensions/FP/registers/HIDDEN/group.yaml",
        "isa/extensions/VECTOR/registers/HIDDEN/group.yaml",
        "isa/extensions/CFI/registers/HIDDEN/group.yaml",
    ];
    for file in files {
        fs::write(root.path().join(file), written).expect("the file is written");
    }
    let base = base(root.path());
    let mut modules = fixture::Modules::read(root.path());
    let Err(failures) = Assembled::of(&base, modules.additions(&[])) else {
        panic!("three modules write the values of HIDDEN again");
    };
    // Each later module's three values, once each, whatever the number of modules before it.
    assert_eq!(failures.failures().len(), 9, "{failures:#?}");
    for file in files {
        let found = failures
            .failures()
            .iter()
            .filter(|failure| {
                failure
                    .place()
                    .as_ref()
                    .is_some_and(|place| Path::new(place.source().name()) == root.path().join(file))
            })
            .count();
        assert_eq!(found, 3, "{file}: {failures:#?}");
    }
}

#[test]
fn a_slot_addition_naming_no_slot_fails() {
    let root = fixture::specification();
    let file = "isa/extensions/CFI/event/record.yaml";
    // A described slot that writes no description: an addition to the frame's slot `NOWHERE`.
    let written = "  - name: NOWHERE\n";
    let text = fs::read_to_string(root.path().join(file)).expect("the file reads");
    fs::write(root.path().join(file), format!("{text}{written}")).expect("the file is written");
    let base = base(root.path());
    let mut modules = fixture::Modules::read(root.path());
    let Err(failures) = Assembled::of(&base, modules.additions(&[])) else {
        panic!("CFI adds to a slot no module declares");
    };
    assert_eq!(failures.failures().len(), 1, "{failures:#?}");
    let failure = &failures.failures()[0];
    assert_eq!(failure.kind(), &Kind::NoTarget);
    let place = failure.place().as_ref().expect("a place");
    assert_eq!(Path::new(place.source().name()), root.path().join(file));
    assert_eq!(place.span().offset(), text.len() + "  - ".len());
}

#[test]
fn a_layout_addition_where_no_layout_is_fails() {
    let root = fixture::specification();
    fixture::replaced(
        root.path(),
        "isa/extensions/CFI/control_registers/control_register.yaml",
        "- UINFO\n",
        "- UINFO\n  - BOOTPC\n",
    );
    // BOOTPC has no layout; CFI adds one field to it.
    let file = "isa/extensions/CFI/control_registers/BOOTPC/register.yaml";
    let written = "layout:\n  fields:\n    - name: ADDED\n      letter: A\n      description: d\n";
    let added = root.path().join(file);
    fs::create_dir_all(added.parent().expect("a directory")).expect("the directory is made");
    fs::write(&added, written).expect("the file is written");
    let base = base(root.path());
    let mut modules = fixture::Modules::read(root.path());
    let Err(failures) = Assembled::of(&base, modules.additions(&[])) else {
        panic!("CFI adds a field to a register with no layout");
    };
    assert_eq!(failures.failures().len(), 1, "{failures:#?}");
    let failure = &failures.failures()[0];
    assert_eq!(failure.kind(), &Kind::NoTarget);
    let place = failure.place().as_ref().expect("a place");
    assert_eq!(Path::new(place.source().name()), added);
    assert_eq!(
        place.span().offset(),
        written.find("fields").expect("the layout")
    );
}
