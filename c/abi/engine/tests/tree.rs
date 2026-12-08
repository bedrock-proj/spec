use std::fs;
use std::path::Path;

use bedrock_assembly::failure::Failure;
use bedrock_assembly::failure::kind::Kind;
use bedrock_assembly::tree::tree::Tree as IsaTree;
use bedrock_c_abi::declaration::helper::Helper as HelperDeclaration;
use bedrock_c_abi::declaration::registers::r#return::class::Class as ClassDeclaration;
use bedrock_c_abi::declaration::root::Root;
use bedrock_c_abi::declaration::types::r#type::Type as TypeDeclaration;
use bedrock_c_abi::tree::tree::Tree;
use bedrock_declaration::Context;
use bedrock_declaration::failure::failures::Failures;
use bedrock_declaration::failure::kind::Kind as ReadingKind;
use bedrock_elf::declaration::root::Root as ElfRoot;
use bedrock_elf::tree::tree::Tree as ElfTree;
use bedrock_isa::declaration::module::Module as ModuleDeclaration;

#[path = "../../../../engine/assembly/tests/fixture.rs"]
#[expect(
    dead_code,
    reason = "the fixture's `specification` reads two levels above the crate; the C ABI is three \
              levels below the specification and copies it with `specification_from`"
)]
mod fixture;

/// The specification's directory: `c/abi/engine` is three levels below it.
fn specification() -> &'static Path {
    Path::new(concat!(env!("CARGO_MANIFEST_DIR"), "/../../.."))
}

/// Builds the ISA tree of the specification below `root`, every extension given, and the ELF
/// tree on it, and hands `check` the C ABI tree built on those from the `c/abi` directory there.
fn with_c_abi(root: &Path, check: impl FnOnce(Result<Tree<'_, '_, '_>, Failures<Failure>>)) {
    let mut base: ModuleDeclaration =
        Context::read_root(&root.join("isa")).expect("the base reads");
    let mut modules = fixture::Modules::read(root);
    let mut elf: ElfRoot = Context::read_root(&root.join("elf")).expect("the ELF ABI reads");
    let mut c_abi: Root = Context::read_root(&root.join("c/abi")).expect("the C ABI reads");
    let isa = match IsaTree::of(&mut base, modules.additions(&[])) {
        Ok(isa) => isa,
        Err(failures) => panic!("{failures:#?}"),
    };
    let elf = match ElfTree::of(&isa, &mut elf) {
        Ok(elf) => elf,
        Err(failures) => panic!("{failures:#?}"),
    };
    check(Tree::of(&elf, &mut c_abi));
}

/// Asserts that `failures` is one failure of `kind`, at the first `text` in `file` below `root`.
fn assert_only_at(failures: &Failures<Failure>, kind: &Kind, root: &Path, file: &str, text: &str) {
    assert_eq!(failures.failures().len(), 1, "{failures:#?}");
    let failure = &failures.failures()[0];
    assert_eq!(failure.kind(), kind, "{failures:#?}");
    let source = fs::read_to_string(root.join(file)).expect("the file reads");
    let place = failure.place().as_ref().expect("a place");
    assert_eq!(Path::new(place.source().name()), root.join(file));
    assert_eq!(
        place.span().offset(),
        source.find(text).expect("the text written")
    );
}

#[test]
fn the_c_abi_assembles_on_the_elf_tree() {
    with_c_abi(specification(), |tree| {
        let tree = tree.unwrap_or_else(|failures| panic!("{failures:#?}"));
        let assembled = tree.assembled();
        // A type of `types.yaml` is a member of the types, and a return class a member of
        // `registers/return`.
        let int = assembled
            .find::<TypeDeclaration>("c/abi/types#int")
            .expect("int is a member of the types");
        let general = assembled
            .find::<ClassDeclaration>("c/abi/registers/return#GENERAL")
            .expect("GENERAL is a member of the return registers");
        // `return_class: !ref c/abi/registers/return#GENERAL` is filled with that member.
        let TypeDeclaration::Literal(int) = assembled.found(int).declaration() else {
            panic!("int is written in place");
        };
        let ClassDeclaration::Reference(return_class) = int.return_class() else {
            panic!("int names its return class");
        };
        assert_eq!(return_class.target(), Some(general));
    });
}

#[test]
fn a_helper_type_name_is_a_c_type() {
    with_c_abi(specification(), |tree| {
        let tree = tree.unwrap_or_else(|failures| panic!("{failures:#?}"));
        let assembled = tree.assembled();
        let int128 = assembled
            .find::<TypeDeclaration>("c/abi/types#__int128")
            .expect("__int128 is a member of the types");
        let multi3 = assembled
            .find::<HelperDeclaration>("c/abi/helpers/__multi3")
            .expect("__multi3 is a helper node");
        // `returns: "__int128"` is a name under `c/abi/types` (D15), filled with that member.
        let TypeDeclaration::Reference(returns) = assembled.found(multi3).declaration().returns()
        else {
            panic!("__multi3 names the type it returns");
        };
        assert_eq!(returns.target(), Some(int128));
        assert_eq!(
            returns.resolve(&tree).holder().text(),
            "c/abi/types",
            "the type is held by the types node"
        );
    });

    // A name that is no C type of `types.yaml` names nothing.
    let root = fixture::specification_from(specification());
    fixture::replaced(
        root.path(),
        "c/abi/helpers/__multi3/helper.yaml",
        "\"__int128\"",
        "\"__int129\"",
    );
    with_c_abi(root.path(), |tree| {
        let Err(failures) = tree else {
            panic!("the C ABI tree fails");
        };
        assert_only_at(
            &failures,
            &Kind::NoTarget,
            root.path(),
            "c/abi/helpers/__multi3/helper.yaml",
            "\"__int129\"",
        );
    });
}

#[test]
fn a_preserved_register_range_runs_forward() {
    let root = fixture::specification_from(specification());
    fixture::replaced(
        root.path(),
        "c/abi/registers/preservation.yaml",
        "range: {start: R8, end: R15}",
        "range: {start: R15, end: R8}",
    );
    with_c_abi(root.path(), |tree| {
        let Err(failures) = tree else {
            panic!("the C ABI tree fails");
        };
        assert_only_at(
            &failures,
            &Kind::RangeOrder,
            root.path(),
            "c/abi/registers/preservation.yaml",
            "{start: R15, end: R8}",
        );
    });
}

#[test]
fn an_elf_place_of_the_c_abi_takes_only_a_reference() {
    // `direct` points at an ELF relocation; a relocation written there in place is not read
    // (0078).
    let root = fixture::specification_from(specification());
    fixture::replaced(
        root.path(),
        "c/abi/call_relocation.yaml",
        "direct: !ref elf/relocations/R_BEDROCK_CALL32S",
        "direct: {description: \"A relocation.\"}",
    );
    let Err(failures) = Context::read_root::<Root>(&root.path().join("c/abi")) else {
        panic!("the C ABI fails reading");
    };
    assert_eq!(failures.failures().len(), 1, "{failures:#?}");
    let failure = &failures.failures()[0];
    assert_eq!(failure.kind(), &ReadingKind::ReferenceOnly, "{failures:#?}");
    let file = root.path().join("c/abi/call_relocation.yaml");
    let source = fs::read_to_string(&file).expect("the file reads");
    let place = failure.place().as_ref().expect("a place");
    assert_eq!(Path::new(place.source().name()), file);
    assert_eq!(
        place.span().offset(),
        source.find("{description").expect("the text written")
    );
}

#[test]
fn a_tree_is_built_again_from_the_same_declarations() {
    let root = specification();
    let mut base: ModuleDeclaration =
        Context::read_root(&root.join("isa")).expect("the base reads");
    let mut modules = fixture::Modules::read(root);
    let mut elf: ElfRoot = Context::read_root(&root.join("elf")).expect("the ELF ABI reads");
    let mut c_abi: Root = Context::read_root(&root.join("c/abi")).expect("the C ABI reads");
    // The ISA and ELF trees live on while the C ABI tree is built, dropped and built again from
    // its root.
    let isa = match IsaTree::of(&mut base, modules.additions(&[])) {
        Ok(isa) => isa,
        Err(failures) => panic!("{failures:#?}"),
    };
    let elf = match ElfTree::of(&isa, &mut elf) {
        Ok(elf) => elf,
        Err(failures) => panic!("{failures:#?}"),
    };
    for _ in 0..2 {
        let tree = Tree::of(&elf, &mut c_abi).unwrap_or_else(|failures| panic!("{failures:#?}"));
        // `direct: !ref elf/relocations/R_BEDROCK_CALL32S`.
        let direct = tree.assembled().root().call_relocation().forms().direct();
        assert_eq!(
            direct.resolve(&tree).path().text(),
            "elf/relocations/R_BEDROCK_CALL32S"
        );
    }
}

#[test]
fn a_reference_to_another_kind_of_the_elf_abi_fails() {
    // `elf/code_models/low` is a code model of the ELF ABI, not a relocation.
    let root = fixture::specification_from(specification());
    let file = "c/abi/call_relocation.yaml";
    fixture::replaced(
        root.path(),
        file,
        "!ref elf/relocations/R_BEDROCK_CALL32S",
        "!ref elf/code_models/low",
    );
    with_c_abi(root.path(), |tree| {
        let Err(failures) = tree else {
            panic!("the C ABI tree fails");
        };
        assert_only_at(
            &failures,
            &Kind::WrongKind,
            root.path(),
            file,
            "!ref elf/code_models/low",
        );
    });
}

#[test]
fn a_repeated_c_abi_path_fails() {
    // Two return classes named `GENERAL` are both at `c/abi/registers/return#GENERAL`.
    let root = fixture::specification_from(specification());
    let file = "c/abi/registers/return.yaml";
    fixture::replaced(
        root.path(),
        file,
        "  GENERAL_PAIR:",
        "  \"GENERAL\":\n    registers: !ref isa/registers/GENERAL/R1\n  GENERAL_PAIR:",
    );
    with_c_abi(root.path(), |tree| {
        let Err(failures) = tree else {
            panic!("the C ABI tree fails");
        };
        assert_only_at(
            &failures,
            &Kind::Repeated("c/abi/registers/return#GENERAL".to_owned()),
            root.path(),
            file,
            "\"GENERAL\"",
        );
    });
}

#[test]
fn a_c_abi_addition_has_no_target() {
    // A type with no required key is read as an addition, and the C ABI has nothing an addition
    // adds to.
    let root = fixture::specification_from(specification());
    let file = "c/abi/types.yaml";
    fixture::replaced(root.path(), file, "types:\n", "types:\n  - name: added\n");
    with_c_abi(root.path(), |tree| {
        let Err(failures) = tree else {
            panic!("the C ABI tree fails");
        };
        assert_only_at(&failures, &Kind::NoTarget, root.path(), file, "name: added");
    });
}
