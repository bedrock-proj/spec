use std::fs;
use std::path::Path;

use bedrock_assembly::failure::Failure;
use bedrock_assembly::failure::kind::Kind;
use bedrock_assembly::node::node::Node;
use bedrock_assembly::tree::tree::Tree as IsaTree;
use bedrock_declaration::Context;
use bedrock_declaration::failure::failures::Failures;
use bedrock_declaration::failure::kind::Kind as ReadingKind;
use bedrock_declaration::set::Set;
use bedrock_elf::declaration::code_model::CodeModel as CodeModelDeclaration;
use bedrock_elf::declaration::properties::property::Property as PropertyDeclaration;
use bedrock_elf::declaration::properties::property::bit::Bit as BitDeclaration;
use bedrock_elf::declaration::relocation::Relocation as RelocationDeclaration;
use bedrock_elf::declaration::root::Root;
use bedrock_elf::tree::tree::Tree;
use bedrock_isa::declaration::module::Module as ModuleDeclaration;

#[path = "../../../engine/assembly/tests/fixture.rs"]
mod fixture;

/// The specification's directory: `elf/engine` is two levels below it.
fn specification() -> &'static Path {
    Path::new(concat!(env!("CARGO_MANIFEST_DIR"), "/../.."))
}

/// Builds the ISA tree of the specification below `root`, every extension given, and hands
/// `check` the ELF tree built on it from the `elf` directory there.
fn with_elf(root: &Path, check: impl FnOnce(Result<Tree<'_, '_, '_>, Failures<Failure>>)) {
    let mut base: ModuleDeclaration =
        Context::read_root(&root.join("isa")).expect("the base reads");
    let mut modules = fixture::Modules::read(root);
    let mut elf: Root = Context::read_root(&root.join("elf")).expect("the ELF ABI reads");
    let isa = match IsaTree::of(&mut base, modules.additions(&[])) {
        Ok(isa) => isa,
        Err(failures) => panic!("{failures:#?}"),
    };
    check(Tree::of(&isa, &mut elf));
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
fn elf_assembles_on_the_isa_tree() {
    with_elf(specification(), |tree| {
        let tree = tree.unwrap_or_else(|failures| panic!("{failures:#?}"));
        let assembled = tree.assembled();
        let relocation = assembled
            .find::<RelocationDeclaration>("elf/relocations/R_BEDROCK_ABS32S")
            .expect("R_BEDROCK_ABS32S is a relocation node");
        // The low code model's first relocation, `!ref elf/relocations/R_BEDROCK_ABS32S`, is
        // filled with that node.
        let low = assembled
            .find::<CodeModelDeclaration>("elf/code_models/low")
            .expect("the low code model is a node");
        let Set::List(relocations, _) = assembled.found(low).declaration().relocations() else {
            panic!("the low code model lists its relocations");
        };
        let Set::Item(RelocationDeclaration::Reference(first)) = &relocations[0] else {
            panic!("its first relocation is a reference");
        };
        assert_eq!(first.target(), Some(relocation));
        assert_eq!(
            first.resolve(&tree).path().text(),
            "elf/relocations/R_BEDROCK_ABS32S"
        );
    });
}

#[test]
fn an_elf_bit_sees_an_extension() {
    with_elf(specification(), |tree| {
        let tree = tree.unwrap_or_else(|failures| panic!("{failures:#?}"));
        let bit = tree
            .assembled()
            .find::<BitDeclaration>(
                "elf/properties#GNU_PROPERTY_BEDROCK_ISA_1_NEEDED.GNU_PROPERTY_BEDROCK_ISA_1_FP",
            )
            .expect("the FP bit is a member of its property");
        let BitDeclaration::Literal(bit) = tree.assembled().found(bit).declaration() else {
            panic!("the bit is written in place");
        };
        // `extension: !ref isa/extensions/FP` names the extension node, which the ELF ABI sees.
        let Some(extension) = bit.extension() else {
            panic!("the bit names its extension");
        };
        assert_eq!(extension.resolve(&tree).path().text(), "isa/extensions/FP");
    });
}

#[test]
fn bits_of_names_a_property_of_the_same_file() {
    with_elf(specification(), |tree| {
        let tree = tree.unwrap_or_else(|failures| panic!("{failures:#?}"));
        let assembled = tree.assembled();
        let used = assembled
            .find::<PropertyDeclaration>("elf/properties#GNU_PROPERTY_BEDROCK_ISA_1_USED")
            .expect("ISA_1_USED is a member of the properties");
        let needed = assembled
            .find::<PropertyDeclaration>("elf/properties#GNU_PROPERTY_BEDROCK_ISA_1_NEEDED")
            .expect("ISA_1_NEEDED is a member of the properties");
        let PropertyDeclaration::Literal(used) = assembled.found(used).declaration() else {
            panic!("ISA_1_USED is written in place");
        };
        let bits_of = used.bits_of().as_ref().expect("ISA_1_USED shares bits");
        assert_eq!(bits_of.target(), Some(needed));
    });

    // A name no property of the file has resolves to nothing.
    let root = fixture::specification();
    fixture::replaced(
        root.path(),
        "elf/properties.yaml",
        "bits_of: GNU_PROPERTY_BEDROCK_ISA_1_NEEDED",
        "bits_of: GNU_PROPERTY_BEDROCK_ISA_1_WANTED",
    );
    with_elf(root.path(), |tree| {
        let Err(failures) = tree else {
            panic!("the ELF tree fails");
        };
        assert_only_at(
            &failures,
            &Kind::Unresolved,
            root.path(),
            "elf/properties.yaml",
            "GNU_PROPERTY_BEDROCK_ISA_1_WANTED",
        );
    });
}

#[test]
fn a_dwarf_member_set_names_its_group() {
    // `R0` is GENERAL's; `F0` is FLOAT's, so under `collection: !ref isa/registers/GENERAL` it
    // names nothing.
    let root = fixture::specification();
    fixture::replaced(
        root.path(),
        "elf/dwarf.yaml",
        "range: {start: R0, end: R15}",
        "range: {start: F0, end: R15}",
    );
    with_elf(root.path(), |tree| {
        let Err(failures) = tree else {
            panic!("the ELF tree fails");
        };
        assert_only_at(
            &failures,
            &Kind::NoTarget,
            root.path(),
            "elf/dwarf.yaml",
            "F0, end: R15",
        );
    });
}

#[test]
fn a_dwarf_register_range_runs_forward() {
    let root = fixture::specification();
    fixture::replaced(
        root.path(),
        "elf/dwarf.yaml",
        "range: {start: R0, end: R15}",
        "range: {start: R15, end: R0}",
    );
    with_elf(root.path(), |tree| {
        let Err(failures) = tree else {
            panic!("the ELF tree fails");
        };
        assert_only_at(
            &failures,
            &Kind::RangeOrder,
            root.path(),
            "elf/dwarf.yaml",
            "{start: R15, end: R0}",
        );
    });
}

#[test]
fn an_isa_place_of_the_elf_abi_takes_only_a_reference() {
    // `return_address` points at an ISA register; a register written there in place is no
    // longer read (0078).
    let root = fixture::specification();
    fixture::replaced(
        root.path(),
        "elf/dwarf.yaml",
        "return_address: !ref isa/registers/SPECIAL/PC",
        "return_address: {description: \"A register.\"}",
    );
    let Err(failures) = Context::read_root::<Root>(&root.path().join("elf")) else {
        panic!("the ELF ABI fails reading");
    };
    assert_eq!(failures.failures().len(), 1, "{failures:#?}");
    let failure = &failures.failures()[0];
    assert_eq!(failure.kind(), &ReadingKind::ReferenceOnly, "{failures:#?}");
    let file = root.path().join("elf/dwarf.yaml");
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
    let mut elf: Root = Context::read_root(&root.join("elf")).expect("the ELF ABI reads");
    // The ISA tree lives on while the ELF tree is built, dropped and built again from its root.
    let isa = match IsaTree::of(&mut base, modules.additions(&[])) {
        Ok(isa) => isa,
        Err(failures) => panic!("{failures:#?}"),
    };
    for _ in 0..2 {
        let tree = Tree::of(&isa, &mut elf).unwrap_or_else(|failures| panic!("{failures:#?}"));
        let assembled = tree.assembled();
        // The low code model's first relocation, `!ref elf/relocations/R_BEDROCK_ABS32S`.
        let low = assembled
            .find::<CodeModelDeclaration>("elf/code_models/low")
            .expect("the low code model is a node");
        let Set::List(relocations, _) = assembled.found(low).declaration().relocations() else {
            panic!("the low code model lists its relocations");
        };
        let Set::Item(RelocationDeclaration::Reference(first)) = &relocations[0] else {
            panic!("its first relocation is a reference");
        };
        assert_eq!(
            first.resolve(&tree).path().text(),
            "elf/relocations/R_BEDROCK_ABS32S"
        );
    }
}

#[test]
fn a_reference_to_another_kind_of_the_elf_abi_fails() {
    // `elf/code_models/medium` is a code model of the ELF ABI, not a relocation.
    let root = fixture::specification();
    let file = "elf/code_models/low/code_model.yaml";
    fixture::replaced(
        root.path(),
        file,
        "!ref elf/relocations/R_BEDROCK_ABS32S",
        "!ref elf/code_models/medium",
    );
    with_elf(root.path(), |tree| {
        let Err(failures) = tree else {
            panic!("the ELF tree fails");
        };
        assert_only_at(
            &failures,
            &Kind::WrongKind,
            root.path(),
            file,
            "!ref elf/code_models/medium",
        );
    });
}

#[test]
fn a_repeated_elf_path_fails() {
    // The bit `C` of the property `A.B` and the bit `B.C` of the property `A` are both at
    // `elf/properties#A.B.C`.
    let root = fixture::specification();
    let file = "elf/properties.yaml";
    fixture::replaced(
        root.path(),
        file,
        "name: GNU_PROPERTY_BEDROCK_FEATURE_1_AND",
        "name: A.B",
    );
    fixture::replaced(
        root.path(),
        file,
        "name: GNU_PROPERTY_BEDROCK_FEATURE_1_CFI",
        "name: C",
    );
    fixture::replaced(
        root.path(),
        file,
        "name: GNU_PROPERTY_BEDROCK_ISA_1_NEEDED",
        "name: A",
    );
    fixture::replaced(
        root.path(),
        file,
        "name: GNU_PROPERTY_BEDROCK_ISA_1_FP",
        "name: B.C",
    );
    with_elf(root.path(), |tree| {
        let Err(failures) = tree else {
            panic!("the ELF tree fails");
        };
        assert_only_at(
            &failures,
            &Kind::Repeated("elf/properties#A.B.C".to_owned()),
            root.path(),
            file,
            "B.C",
        );
    });
}

#[test]
fn an_elf_addition_has_no_target() {
    // A property with no required key is read as an addition, and the ELF ABI has nothing an
    // addition adds to.
    let root = fixture::specification();
    let file = "elf/properties.yaml";
    fixture::replaced(
        root.path(),
        file,
        "properties:\n",
        "properties:\n  - name: GNU_PROPERTY_BEDROCK_ADDED\n",
    );
    with_elf(root.path(), |tree| {
        let Err(failures) = tree else {
            panic!("the ELF tree fails");
        };
        assert_only_at(
            &failures,
            &Kind::NoTarget,
            root.path(),
            file,
            "name: GNU_PROPERTY_BEDROCK_ADDED",
        );
    });
}
