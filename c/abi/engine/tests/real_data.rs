use std::collections::BTreeMap;
use std::fs;
use std::path::{Path, PathBuf};

use bedrock_assembly::addition::Addition;
use bedrock_assembly::tree::tree::Tree as IsaTree;
use bedrock_c_abi::tree::tree::Tree;
use bedrock_declaration::Context;
use bedrock_declaration::Failures;
use bedrock_declaration::reading::file::from_root::FromRoot;
use bedrock_elf::tree::tree::Tree as ElfTree;
use bedrock_isa::declaration::instruction::Instruction;
use bedrock_isa::declaration::instructions::Instructions;

/// The specification's directory: `c/abi/engine` is three levels below it.
fn specification() -> PathBuf {
    Path::new(env!("CARGO_MANIFEST_DIR"))
        .join("../../..")
        .canonicalize()
        .expect("the specification directory")
}

/// Reads a root, keeping its failures.
fn read<T: FromRoot>(directory: &Path, failures: &mut Vec<(PathBuf, Failures)>) {
    if let Err(failure) = Context::read_root::<T>(directory) {
        failures.push((directory.to_path_buf(), failure));
    }
}

/// Every YAML file under `directory`, leaving out the crates.
fn yaml_files(directory: &Path, files: &mut Vec<PathBuf>) {
    for entry in fs::read_dir(directory).expect("a directory") {
        let path = entry.expect("an entry").path();
        if path.is_dir() {
            if path.file_name().is_some_and(|name| name != "engine") {
                yaml_files(&path, files);
            }
        } else if path
            .extension()
            .is_some_and(|extension| extension == "yaml")
        {
            files.push(path);
        }
    }
}

/// The nine starting points read every YAML file of the specification once, with no failure (0042).
#[test]
fn the_nine_roots_read_every_file_once() {
    let specification = specification();
    let isa = specification.join("isa");
    let extensions = isa.join("extensions");
    let mut failures = Vec::new();
    read::<bedrock_isa::declaration::module::Module>(&isa, &mut failures);
    read::<bedrock_cfi::declaration::module::Module>(&extensions.join("CFI"), &mut failures);
    read::<bedrock_fp::declaration::module::Module>(&extensions.join("FP"), &mut failures);
    read::<Instructions<bedrock_fptransa::declaration::instruction::Instruction>>(
        &extensions.join("FPTRANSA"),
        &mut failures,
    );
    read::<bedrock_vector::declaration::module::Module>(&extensions.join("VECTOR"), &mut failures);
    read::<Instructions<bedrock_vectorfp::declaration::instruction::Instruction>>(
        &extensions.join("VECTORFP"),
        &mut failures,
    );
    read::<Instructions<Instruction>>(&extensions.join("WAIT"), &mut failures);
    read::<bedrock_elf::declaration::root::Root>(&specification.join("elf"), &mut failures);
    read::<bedrock_c_abi::declaration::root::Root>(&specification.join("c/abi"), &mut failures);
    assert!(failures.is_empty(), "{failures:#?}");

    let mut reads: BTreeMap<PathBuf, usize> = BTreeMap::new();
    for path in Context::take_read_paths() {
        let path = path.canonicalize().expect("a file read");
        *reads.entry(path).or_default() += 1;
    }
    let mut files = Vec::new();
    for directory in ["isa", "elf", "c"] {
        yaml_files(&specification.join(directory), &mut files);
    }
    files.sort();
    let unread: Vec<_> = files
        .iter()
        .filter(|file| !reads.contains_key(*file))
        .collect();
    let repeated: Vec<_> = reads.iter().filter(|(_, count)| **count > 1).collect();
    assert!(unread.is_empty(), "files not read: {unread:#?}");
    assert!(
        repeated.is_empty(),
        "files read more than once: {repeated:#?}"
    );
    assert_eq!(reads.len(), files.len());
}

/// The nine starting points assemble: the ISA tree of the base and every extension, the ELF tree
/// on it, and the C ABI tree on both, each with no failure. Each passed the check that every
/// reference is filled, so every reference of the specification is resolved.
#[test]
fn the_whole_specification_assembles() {
    let specification = specification();
    let extensions = specification.join("isa/extensions");
    let mut base: bedrock_isa::declaration::module::Module =
        Context::read_root(&specification.join("isa")).expect("the base reads");
    let mut fp: bedrock_fp::declaration::module::Module =
        Context::read_root(&extensions.join("FP")).expect("FP reads");
    let mut fptransa: Instructions<bedrock_fptransa::declaration::instruction::Instruction> =
        Context::read_root(&extensions.join("FPTRANSA")).expect("FPTRANSA reads");
    let mut vector: bedrock_vector::declaration::module::Module =
        Context::read_root(&extensions.join("VECTOR")).expect("VECTOR reads");
    let mut vectorfp: Instructions<bedrock_vectorfp::declaration::instruction::Instruction> =
        Context::read_root(&extensions.join("VECTORFP")).expect("VECTORFP reads");
    let mut wait: Instructions<Instruction> =
        Context::read_root(&extensions.join("WAIT")).expect("WAIT reads");
    let mut cfi: bedrock_cfi::declaration::module::Module =
        Context::read_root(&extensions.join("CFI")).expect("CFI reads");
    let mut elf: bedrock_elf::declaration::root::Root =
        Context::read_root(&specification.join("elf")).expect("the ELF ABI reads");
    let mut c_abi: bedrock_c_abi::declaration::root::Root =
        Context::read_root(&specification.join("c/abi")).expect("the C ABI reads");

    let additions = vec![
        Addition::of("FP", &mut fp),
        Addition::of("FPTRANSA", &mut fptransa),
        Addition::of("VECTOR", &mut vector),
        Addition::of("VECTORFP", &mut vectorfp),
        Addition::of("WAIT", &mut wait),
        Addition::of("CFI", &mut cfi),
    ];
    let isa = IsaTree::of(&mut base, additions).unwrap_or_else(|failures| panic!("{failures:#?}"));
    let elf = ElfTree::of(&isa, &mut elf).unwrap_or_else(|failures| panic!("{failures:#?}"));
    if let Err(failures) = Tree::of(&elf, &mut c_abi) {
        panic!("{failures:#?}");
    }
}
