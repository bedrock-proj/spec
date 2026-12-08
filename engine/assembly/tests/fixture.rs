use std::fs;
use std::path::Path;

use bedrock_assembly::addition::Addition;
use bedrock_assembly::extension_module::ExtensionModule;
use bedrock_declaration::Context;
use derive_getters::Getters;
use tempfile::TempDir;

/// A copy of the `isa`, `elf` and `c` directories, without the directories named `engine`, of
/// the specification two levels above the crate under test.
///
/// # Panics
/// When a file cannot be copied.
#[must_use]
pub fn specification() -> TempDir {
    specification_from(&Path::new(env!("CARGO_MANIFEST_DIR")).join("../.."))
}

/// A copy of the `isa`, `elf` and `c` directories of the specification at `source`, without the
/// directories named `engine`.
///
/// # Panics
/// When a file cannot be copied.
#[must_use]
pub fn specification_from(source: &Path) -> TempDir {
    let root = TempDir::new().unwrap();
    for name in ["isa", "elf", "c"] {
        copied(&source.join(name), &root.path().join(name));
    }
    root
}

/// Replaces the first `from` in `file` below `root` with `to`.
///
/// # Panics
/// When the file cannot be read or written, or `from` is absent.
pub fn replaced(root: &Path, file: &str, from: &str, to: &str) {
    let path = root.join(file);
    let text = fs::read_to_string(&path).unwrap();
    assert!(text.contains(from), "`{from}` is not in {file}");
    fs::write(&path, text.replacen(from, to, 1)).unwrap();
}

fn copied(from: &Path, to: &Path) {
    fs::create_dir_all(to).unwrap();
    for entry in fs::read_dir(from).unwrap() {
        let entry = entry.unwrap();
        let target = to.join(entry.file_name());
        if entry.file_type().unwrap().is_dir() {
            if entry.file_name() != "engine" {
                copied(&entry.path(), &target);
            }
        } else {
            fs::copy(entry.path(), target).unwrap();
        }
    }
}

/// The names of the extensions, in the order of the list.
const NAMES: [&str; 6] = ["FP", "FPTRANSA", "VECTOR", "VECTORFP", "WAIT", "CFI"];

/// The modules of the extensions, read from `isa/extensions` below a specification's root.
#[derive(Getters)]
pub struct Modules {
    fp: bedrock_fp::declaration::module::Module,
    fptransa: bedrock_fptransa::declaration::module::Module,
    vector: bedrock_vector::declaration::module::Module,
    vectorfp: bedrock_vectorfp::declaration::module::Module,
    wait: bedrock_isa::declaration::instructions::Instructions,
    cfi: bedrock_cfi::declaration::module::Module,
}

impl Modules {
    /// # Panics
    /// When an extension does not read.
    #[must_use]
    pub fn read(root: &Path) -> Self {
        let directories = NAMES.map(|name| root.join("isa/extensions").join(name));
        let [fp, fptransa, vector, vectorfp, wait, cfi] = &directories;
        Self {
            fp: Context::read_root(fp).expect("FP reads"),
            fptransa: Context::read_root(fptransa).expect("FPTRANSA reads"),
            vector: Context::read_root(vector).expect("VECTOR reads"),
            vectorfp: Context::read_root(vectorfp).expect("VECTORFP reads"),
            wait: Context::read_root(wait).expect("WAIT reads"),
            cfi: Context::read_root(cfi).expect("CFI reads"),
        }
    }

    /// The additions of every extension but those named in `without`, in the order of the list.
    /// They borrow the modules as `&mut` (0046).
    #[must_use]
    pub fn additions<'d>(&'d mut self, without: &[&str]) -> Vec<Addition<'d>> {
        let modules: [&'d mut dyn ExtensionModule<'d>; 6] = [
            &mut self.fp,
            &mut self.fptransa,
            &mut self.vector,
            &mut self.vectorfp,
            &mut self.wait,
            &mut self.cfi,
        ];
        modules
            .into_iter()
            .zip(NAMES)
            .filter(|(_, name)| !without.contains(name))
            .map(|(module, name)| Addition::of(name, module))
            .collect()
    }
}
