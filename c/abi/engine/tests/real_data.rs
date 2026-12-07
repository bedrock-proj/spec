use std::collections::BTreeMap;
use std::fs;
use std::path::{Path, PathBuf};

use bedrock_declaration::Context;
use bedrock_declaration::Failures;
use bedrock_declaration::reading::from_fields::FromFields;
use bedrock_isa::declaration::instruction::Instruction;
use bedrock_isa::declaration::instructions::InstructionsLiteral;

/// The specification's directory: `c/abi/engine` is three levels below it.
fn specification() -> PathBuf {
    Path::new(env!("CARGO_MANIFEST_DIR"))
        .join("../../..")
        .canonicalize()
        .expect("the specification directory")
}

/// Reads a root, keeping its failures.
fn read<T: FromFields>(directory: &Path, failures: &mut Vec<(PathBuf, Failures)>) {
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
    read::<bedrock_isa::declaration::module::ModuleLiteral>(&isa, &mut failures);
    read::<bedrock_cfi::declaration::module::ModuleLiteral>(&extensions.join("CFI"), &mut failures);
    read::<bedrock_fp::declaration::module::ModuleLiteral>(&extensions.join("FP"), &mut failures);
    read::<InstructionsLiteral<bedrock_fptransa::declaration::instruction::Instruction>>(
        &extensions.join("FPTRANSA"),
        &mut failures,
    );
    read::<bedrock_vector::declaration::module::ModuleLiteral>(
        &extensions.join("VECTOR"),
        &mut failures,
    );
    read::<InstructionsLiteral<bedrock_vectorfp::declaration::instruction::Instruction>>(
        &extensions.join("VECTORFP"),
        &mut failures,
    );
    read::<InstructionsLiteral<Instruction>>(&extensions.join("WAIT"), &mut failures);
    read::<bedrock_elf::declaration::root::RootLiteral>(&specification.join("elf"), &mut failures);
    read::<bedrock_c_abi::declaration::root::RootLiteral>(
        &specification.join("c/abi"),
        &mut failures,
    );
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
