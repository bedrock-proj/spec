//! Pass 2's walk: every reference is handed to the resolver once, in an item or an addition.

use std::fs;
use std::path::Path as FsPath;

use bedrock_declaration::collection::List;
use bedrock_declaration::reading::from_yaml::FromYaml;
use bedrock_declaration::reference::Reference;
use bedrock_declaration::reference::fill::Fill;
use bedrock_declaration::reference::id::Id;
use bedrock_declaration::reference::path::Path;
use bedrock_declaration::reference::references::References;
use bedrock_declaration::set::Set;
use bedrock_declaration::value::integer::Integer;
use bedrock_declaration::{Context, Failures, declaration};
use tempfile::TempDir;

#[declaration(referable)]
pub struct Sample {
    #[yaml(key = "of")]
    of: Option<Reference<Sample>>,
}

#[declaration]
pub struct Leaf {
    #[yaml(key = "of")]
    of: Option<Reference<Sample>>,
}

#[declaration]
pub struct Parent {
    #[yaml(key = "count")]
    count: Integer,
    #[yaml(key = "children")]
    children: Option<List<Leaf>>,
}

#[declaration]
pub struct Holder {
    #[yaml(key = "one")]
    one: Sample,
    #[yaml(key = "many")]
    many: Set<Sample>,
    #[yaml(key = "by_name")]
    by_name: Sample,
}

#[declaration]
pub struct Listed {
    #[yaml(key = "items")]
    items: List<Parent>,
}

/// Collects the path of each reference and fills it with the order it came in.
#[derive(Default)]
struct Recorder {
    paths: Vec<Path>,
}

impl Fill<Sample> for Recorder {
    fn fill(&mut self, reference: &Reference<Sample>) {
        let index = u32::try_from(self.paths.len()).expect("a small count");
        self.paths.push(reference.path().clone());
        reference.fill(Id::of(index));
    }
}

fn read<T: FromYaml>(yaml: &str) -> Result<T, Failures> {
    let directory = TempDir::new().expect("a temporary directory");
    let path = directory.path().join("root.yaml");
    fs::write(&path, yaml).expect("the file is written");
    Context::read_file(FsPath::new(&path), None)
}

#[test]
fn every_reference_is_handed_once() {
    let holder: Holder =
        read("one: !ref isa/x\nmany: [!ref isa/y, !ref isa/z]\nby_name: S\n").expect("the holder");
    let mut recorder = Recorder::default();
    holder.resolve_references(&mut recorder);
    assert_eq!(
        recorder.paths,
        [
            Path::Absolute("isa/x".to_owned()),
            Path::Absolute("isa/y".to_owned()),
            Path::Absolute("isa/z".to_owned()),
            Path::Name {
                base: None,
                name: "S".to_owned()
            },
        ]
    );
    let Sample::Reference(one) = holder.one() else {
        panic!("a reference");
    };
    assert_eq!(one.target(), Some(Id::of(0)));
    let Set::List(many, _) = holder.many() else {
        panic!("a list");
    };
    let targets: Vec<_> = many
        .iter()
        .map(|set| {
            let Set::Item(Sample::Reference(reference)) = set else {
                panic!("a reference");
            };
            reference.target()
        })
        .collect();
    assert_eq!(targets, [Some(Id::of(1)), Some(Id::of(2))]);
    let Sample::Reference(by_name) = holder.by_name() else {
        panic!("a reference");
    };
    assert_eq!(by_name.target(), Some(Id::of(3)));
}

#[test]
fn a_literal_is_walked_into() {
    let holder: Holder =
        read("one: {of: !ref isa/x}\nmany: []\nby_name: !ref isa/n\n").expect("the holder");
    let mut recorder = Recorder::default();
    holder.resolve_references(&mut recorder);
    assert_eq!(
        recorder.paths,
        [
            Path::Absolute("isa/x".to_owned()),
            Path::Absolute("isa/n".to_owned())
        ]
    );
}

#[test]
fn an_addition_s_references_are_walked() {
    // C writes no `count`, which a parent requires: it is read as an addition (0092).
    let listed: Listed = read(
        "items:\n  - name: A\n    count: 1\n    children:\n      - name: B\n  - name: C\n    children:\n      - name: D\n        of: !ref isa/b\n",
    )
    .expect("the list");
    let mut recorder = Recorder::default();
    listed.resolve_references(&mut recorder);
    assert_eq!(recorder.paths, [Path::Absolute("isa/b".to_owned())]);
}
