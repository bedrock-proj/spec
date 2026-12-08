use std::path::Path;

use bedrock_assembly::failure::kind::Kind;
use bedrock_assembly::module::Module;
use bedrock_assembly::node::keeps::Keeps;
use bedrock_assembly::node::node::Node;
use bedrock_assembly::tree::assembled::Assembled;
use bedrock_assembly::tree::lookup::Lookup;
use bedrock_cfi::declaration::landing::Landing as LandingDeclaration;
use bedrock_declaration::Context;
use bedrock_declaration::augment::element::Element;
use bedrock_declaration::layout::layout_field::LayoutField;
use bedrock_declaration::reading::located::Located;
use bedrock_declaration::set::Set;
use bedrock_declaration::table::entry::Entry;
use bedrock_isa::declaration::cpuid::class::Class as CpuidClassDeclaration;
use bedrock_isa::declaration::cpuid::class::leaf::Leaf as LeafDeclaration;
use bedrock_isa::declaration::cpuid::class::leaf::index::Index as IndexDeclaration;
use bedrock_isa::declaration::cpuid::class::leaf::index::Kind as IndexKind;
use bedrock_isa::declaration::event::class::Class as EventClassDeclaration;
use bedrock_isa::declaration::extension::Extension as ExtensionDeclaration;
use bedrock_isa::declaration::instruction::any_instruction::AnyInstruction;
use bedrock_isa::declaration::instruction::operand::width::Width;
use bedrock_isa::declaration::module::Module as ModuleDeclaration;
use bedrock_isa::declaration::record::Record as RecordDeclaration;
use bedrock_isa::declaration::register::Register as RegisterDeclaration;
use bedrock_isa::declaration::register::group::Group as GroupDeclaration;
use bedrock_isa::declaration::register::role::any_role::AnyRole;

mod fixture;

fn base(root: &Path) -> ModuleDeclaration {
    Context::read_root(&root.join("isa")).expect("the base reads")
}

#[test]
fn extensions_are_joined_in_depends_order() {
    let root = Path::new(env!("CARGO_MANIFEST_DIR")).join("../..");
    let base = base(&root);
    let mut modules = fixture::Modules::read(&root);
    let Ok(assembled) = Assembled::of(&base, modules.additions(&[])) else {
        panic!("the specification assembles");
    };
    let order: Vec<_> = assembled
        .extensions()
        .iter()
        .map(|extension| extension.path().text())
        .collect();
    let position = |name: &str| {
        order
            .iter()
            .position(|path| path.ends_with(name))
            .unwrap_or_else(|| panic!("{name} in {order:?}"))
    };
    assert_eq!(order.len(), 6, "{order:?}");
    assert!(position("/FP") < position("/FPTRANSA"));
    assert!(position("/FP") < position("/VECTORFP"));
    assert!(position("/VECTOR") < position("/VECTORFP"));
    // Those of one rank are in list order: FP, VECTOR, WAIT and CFI, then FPTRANSA, then VECTORFP.
    assert_eq!(
        order,
        [
            "isa/extensions/FP",
            "isa/extensions/VECTOR",
            "isa/extensions/WAIT",
            "isa/extensions/CFI",
            "isa/extensions/FPTRANSA",
            "isa/extensions/VECTORFP",
        ]
    );
    // An extension node is an item of the base's list, so it is the base's (0043).
    for extension in assembled.extensions() {
        assert_eq!(extension.module(), Module::Base);
    }
}

#[test]
fn the_children_of_an_addition_are_built_in_its_module() {
    let root = Path::new(env!("CARGO_MANIFEST_DIR")).join("../..");
    let base = base(&root);
    let mut modules = fixture::Modules::read(&root);
    let Ok(assembled) = Assembled::of(&base, modules.additions(&[])) else {
        panic!("the specification assembles");
    };
    let module_of = |path: &str| {
        let id = assembled
            .find::<dyn AnyInstruction>(path)
            .unwrap_or_else(|| panic!("{path}"));
        Lookup::<dyn AnyInstruction>::paths(assembled.target_paths())
            .found(id)
            .module()
    };
    assert_eq!(module_of("isa/instructions/FADD"), Module::Extension(0));
    assert_eq!(module_of("isa/instructions/JMP"), Module::Base);
    assert!(
        assembled
            .find::<LandingDeclaration>("isa/landing")
            .is_some()
    );
    // Nothing is found by the path of an extension's directory (0092).
    assert!(
        assembled
            .find::<dyn AnyInstruction>("isa/extensions/FP/instructions/FADD")
            .is_none()
    );
}

#[test]
fn the_nodes_and_members_of_fp_are_found() {
    let root = Path::new(env!("CARGO_MANIFEST_DIR")).join("../..");
    let base = base(&root);
    let mut modules = fixture::Modules::read(&root);
    let Ok(assembled) = Assembled::of(&base, modules.additions(&[])) else {
        panic!("the specification assembles");
    };
    // The roles of the base and of FP are one role record, which keeps each module's
    // declaration in module order (0092).
    let role = assembled
        .find::<dyn AnyRole>("isa/registers/role")
        .expect("the role record");
    let found = Lookup::<dyn AnyRole>::paths(assembled.target_paths()).found(role);
    assert_eq!(found.module(), Module::Base);
    let modules: Vec<Module> = found
        .declarations()
        .kept()
        .iter()
        .map(|&(_, module)| module)
        .collect();
    assert_eq!(modules, [Module::Base, Module::Extension(0)]);
    assert!(
        assembled
            .find::<dyn AnyRole>("isa/extensions/FP/registers/role")
            .is_none()
    );
    assert!(assembled.find::<dyn Width>("isa/size#H").is_some());
    assert!(assembled.find::<dyn Entry>("isa/size#H").is_some());
    assert!(
        assembled
            .find::<dyn Entry>("isa/float_condition#GT")
            .is_some()
    );
    assert!(
        assembled
            .find::<GroupDeclaration>("isa/registers/FLOAT")
            .is_some()
    );
    // A register FP adds to the base's `HIDDEN` group is a node under the group, in FP's module,
    // and none under FP's own path (0043).
    let added = assembled
        .find::<RegisterDeclaration>("isa/registers/HIDDEN/FP_STATE_MODIFIED")
        .expect("the register FP adds");
    assert_eq!(
        Lookup::<RegisterDeclaration>::paths(assembled.target_paths())
            .found(added)
            .module(),
        Module::Extension(0)
    );
    assert!(
        assembled
            .find::<RegisterDeclaration>("isa/extensions/FP/registers/HIDDEN/FP_STATE_MODIFIED")
            .is_none()
    );
}

#[test]
fn an_extension_without_its_addition_fails() {
    let root = fixture::specification();
    let base = base(root.path());
    let mut modules = fixture::Modules::read(root.path());
    let Err(failures) = Assembled::of(&base, modules.additions(&["CFI"])) else {
        panic!("a listed extension has no addition");
    };
    assert_eq!(failures.failures().len(), 1, "{failures:#?}");
    let failure = &failures.failures()[0];
    assert_eq!(failure.kind(), &Kind::NoAddition);
    let place = failure.place().as_ref().expect("a place");
    assert!(
        place
            .source()
            .name()
            .ends_with("isa/extensions/CFI/extension.yaml"),
        "{}",
        place.source().name()
    );
    let (_, _, listed) = base
        .extensions()
        .items()
        .iter()
        .find(|(name, _, _)| name == "CFI")
        .expect("CFI is listed");
    let Element::Item(declaration) = listed else {
        panic!("an item");
    };
    assert_eq!(place.span(), declaration.place().span());
}

#[test]
fn an_addition_without_a_list_item_fails() {
    let root = fixture::specification();
    fixture::replaced(root.path(), "isa/extensions/extension.yaml", "- WAIT\n", "");
    let base = base(root.path());
    let mut modules = fixture::Modules::read(root.path());
    let Err(failures) = Assembled::of(&base, modules.additions(&[])) else {
        panic!("an addition is paired with no item");
    };
    assert_eq!(failures.failures().len(), 1, "{failures:#?}");
    let failure = &failures.failures()[0];
    assert_eq!(failure.kind(), &Kind::Unpaired("WAIT".to_owned()));
    assert!(failure.place().is_none());
}

#[test]
fn a_depends_cycle_fails_in_each() {
    let root = fixture::specification();
    fixture::replaced(
        root.path(),
        "isa/extensions/FP/extension.yaml",
        "description: Floating-point instructions.\n",
        "description: Floating-point instructions.\ndepends:\n  - !ref isa/extensions/FPTRANSA\n",
    );
    let base = base(root.path());
    let mut modules = fixture::Modules::read(root.path());
    let Err(failures) = Assembled::of(&base, modules.additions(&[])) else {
        panic!("FP and FPTRANSA depend on each other");
    };
    assert_eq!(failures.failures().len(), 2, "{failures:#?}");
    let mut files: Vec<String> = failures
        .failures()
        .iter()
        .map(|failure| {
            assert_eq!(failure.kind(), &Kind::Cycle);
            failure
                .place()
                .as_ref()
                .expect("a place")
                .source()
                .name()
                .to_owned()
        })
        .collect();
    files.sort();
    // Each failure sits at the `depends` reference of its extension.
    for failure in failures.failures() {
        let place = failure.place().as_ref().expect("a place");
        let name = if place.source().name().ends_with("/FP/extension.yaml") {
            "FP"
        } else {
            "FPTRANSA"
        };
        let (_, _, Element::Item(ExtensionDeclaration::Literal(literal))) = base
            .extensions()
            .items()
            .iter()
            .find(|(listed, _, _)| listed == name)
            .expect("listed")
        else {
            panic!("a literal item");
        };
        let Some(Set::List(sets, _)) = literal.depends() else {
            panic!("a list of dependencies");
        };
        let [Set::Item(reference)] = sets.as_slice() else {
            panic!("a single dependency");
        };
        assert_eq!(place.span(), reference.place().span(), "{name}");
    }
    assert!(
        files[0].ends_with("isa/extensions/FP/extension.yaml"),
        "{files:?}"
    );
    assert!(
        files[1].ends_with("isa/extensions/FPTRANSA/extension.yaml"),
        "{files:?}"
    );
}

#[test]
fn an_additions_new_items_are_nodes_and_its_additions_join() {
    let root = Path::new(env!("CARGO_MANIFEST_DIR")).join("../..");
    let base = base(&root);
    let mut modules = fixture::Modules::read(&root);
    let Ok(assembled) = Assembled::of(&base, modules.additions(&[])) else {
        panic!("the specification assembles");
    };
    // An extension's CPUID results are its leaf in the class EXTENSION, which the base declares
    // (0092).
    let leaf = assembled
        .find::<LeafDeclaration>("isa/cpuid/EXTENSION/FP")
        .expect("FP's discovery leaf");
    let found = Lookup::<LeafDeclaration>::paths(assembled.target_paths()).found(leaf);
    assert_eq!(found.module(), Module::Extension(0));
    let class = assembled
        .find::<CpuidClassDeclaration>("isa/cpuid/EXTENSION")
        .expect("the base's class EXTENSION");
    let found = Lookup::<CpuidClassDeclaration>::paths(assembled.target_paths()).found(class);
    assert_eq!(found.module(), Module::Base);
    assert_eq!(found.declarations().kept().len(), 1);
    let index = assembled
        .find::<IndexDeclaration>("isa/cpuid/EXTENSION/FP/FEATURES")
        .expect("FP's own index is a node");
    let found = Lookup::<IndexDeclaration>::paths(assembled.target_paths()).found(index);
    assert_eq!(found.module(), Module::Extension(0));
    assert!(
        assembled
            .find::<LayoutField<IndexKind>>("isa/cpuid/EXTENSION/FP/FEATURES#FP16_CONVERT")
            .is_some()
    );
    assert!(
        assembled
            .find::<IndexDeclaration>("isa/cpuid/EXTENSION/VECTOR/PARAMETERS")
            .is_some()
    );
    assert!(
        assembled
            .find::<IndexDeclaration>("isa/cpuid/FEATURES")
            .is_none()
    );
    // An addition makes no node: the base's node at its path keeps only the base's declaration.
    let hidden = assembled
        .find::<GroupDeclaration>("isa/registers/HIDDEN")
        .expect("the base's HIDDEN");
    let found = Lookup::<GroupDeclaration>::paths(assembled.target_paths()).found(hidden);
    assert_eq!(found.declarations().kept().len(), 1);
    let exception = assembled
        .find::<EventClassDeclaration>("isa/event/EXCEPTION")
        .expect("the base's EXCEPTION");
    let found = Lookup::<EventClassDeclaration>::paths(assembled.target_paths()).found(exception);
    assert_eq!(found.declarations().kept().len(), 1);
    // Nothing is found by the path of an extension's directory.
    assert!(
        assembled
            .find::<RegisterDeclaration>("isa/extensions/CFI/control_registers/UINFO")
            .is_none()
    );
    assert!(
        assembled
            .find::<RecordDeclaration>("isa/extensions/CFI/event/frame")
            .is_none()
    );
}
