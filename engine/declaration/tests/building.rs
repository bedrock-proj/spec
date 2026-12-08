//! Pass 1's walk: what `#[declaration]` hands to a builder, and the path it gives each child.

use std::fs;
use std::path::Path;

use bedrock_declaration::building::adds::Adds;
use bedrock_declaration::building::build::Build;
use bedrock_declaration::building::children::Children;
use bedrock_declaration::building::members::Members;
use bedrock_declaration::building::segments::Segments;
use bedrock_declaration::building::skips_absent::SkipsAbsent;
use bedrock_declaration::collection::{Directory, List};
use bedrock_declaration::failure::place::Place;
use bedrock_declaration::reading::from_yaml::FromYaml;
use bedrock_declaration::reference::Reference;
use bedrock_declaration::value::integer::Integer;
use bedrock_declaration::value::text::Latex;
use bedrock_declaration::{Context, Failures, declaration};
use tempfile::TempDir;

#[declaration(referable)]
pub struct Sample {
    #[yaml(key = "count")]
    count: Integer,
    #[yaml(key = "note")]
    note: Option<Latex>,
}

#[declaration]
pub enum Access {
    #[yaml(word = "read")]
    Read,
    #[yaml(word = "write")]
    Write,
}

#[declaration]
pub struct Root {
    #[yaml(key = "title")]
    title: Latex,
    #[child(list = "sample.yaml", item = "sample.yaml")]
    samples: Directory<Sample>,
    #[child(directory = "parts", file = "access.yaml", part = "access")]
    access: Access,
    #[child(directory = "parts", file = "absent.yaml", part = "absent")]
    absent: Option<Access>,
}

#[declaration]
pub struct Inner {
    #[child(directory = "parts", file = "access.yaml", part = "access")]
    access: Access,
}

#[declaration]
pub struct Outer {
    #[child(directory = "inner", file = "inner.yaml")]
    inner: Inner,
}

/// A child that is the node at its directory.
#[declaration]
pub struct Listed {
    #[child(directory = "inner", file = "inner.yaml", node)]
    inner: Inner,
}

/// Collects the path of each child and of each addition it is handed.
#[derive(Default)]
struct Built {
    paths: Vec<String>,
    additions: Vec<String>,
}

impl<'d> Adds<'d> for Built {
    fn add(&mut self, _addition: &'d Place, at: &Segments<'d>) {
        self.additions.push(at.text());
    }
}

impl SkipsAbsent for Built {}

impl<'d> Build<'d, Sample> for Built {
    fn build(&mut self, _child: &'d Sample, at: Segments<'d>) {
        self.paths.push(at.text());
    }
}

impl<'d> Build<'d, Access> for Built {
    fn build(&mut self, _child: &'d Access, at: Segments<'d>) {
        self.paths.push(at.text());
    }
}

/// A node at its directory: its path, then what it holds below it.
impl<'d> Build<'d, Inner> for Built {
    fn build(&mut self, child: &'d Inner, at: Segments<'d>) {
        self.paths.push(at.text());
        child.build_children(self, &at);
    }
}

fn write(directory: &Path, file: &str, yaml: &str) {
    let path = directory.join(file);
    fs::create_dir_all(path.parent().expect("a parent")).expect("the directory is made");
    fs::write(path, yaml).expect("the file is written");
}

fn read_root<T: FromYaml>(root: &Path, file: &str) -> Result<T, Failures> {
    Context::read_file(&root.join(file), None)
}

#[test]
fn segments_join_parts_and_skip_the_current_directory() {
    let at = Segments::root("isa")
        .joined(".")
        .joined("registers/GENERAL");
    assert_eq!(at.text(), "isa/registers/GENERAL");
    assert_eq!(Segments::root("isa").joined("a").text(), "isa/a");
}

#[test]
fn children_with_a_part_are_built_at_their_path() {
    let directory = TempDir::new().expect("a temporary directory");
    let root = directory.path();
    write(root, "root.yaml", "title: t");
    write(root, "sample.yaml", "- A\n- B");
    write(root, "A/sample.yaml", "count: 1");
    // B writes no `count`, which a sample requires: it is read as an addition (0092).
    write(root, "B/sample.yaml", "{}");
    write(root, "parts/access.yaml", "read");
    let read = read_root::<Root>(root, "root.yaml").expect("the root");
    let mut built = Built::default();
    read.build_children(&mut built, &Segments::root("isa"));
    assert_eq!(built.paths, ["isa/A", "isa/parts/access"]);
    assert_eq!(built.additions, ["isa/B"]);
}

#[test]
fn a_list_hands_its_additions_to_the_builder() {
    let directory = TempDir::new().expect("a temporary directory");
    let root = directory.path();
    write(root, "list.yaml", "- name: A\n  count: 1\n- name: B\n");
    let read = read_root::<List<Sample>>(root, "list.yaml").expect("the list");
    let mut built = Built::default();
    read.build_members(&mut built, &Segments::root("isa").joined("list"));
    assert_eq!(built.paths, ["isa/list#A"]);
    assert_eq!(built.additions, ["isa/list#B"]);
}

#[test]
fn a_child_without_a_part_is_walked_into() {
    let directory = TempDir::new().expect("a temporary directory");
    let root = directory.path();
    write(root, "root.yaml", "{}");
    write(root, "inner/inner.yaml", "{}");
    write(root, "inner/parts/access.yaml", "write");
    let read = read_root::<Outer>(root, "root.yaml").expect("the root");
    let mut built = Built::default();
    read.build_children(&mut built, &Segments::root("isa"));
    assert_eq!(built.paths, ["isa/inner/parts/access"]);
}

#[test]
fn a_node_child_is_built_at_its_directory() {
    let directory = TempDir::new().expect("a temporary directory");
    let root = directory.path();
    write(root, "root.yaml", "{}");
    write(root, "inner/inner.yaml", "{}");
    write(root, "inner/parts/access.yaml", "write");
    let read = read_root::<Listed>(root, "root.yaml").expect("the root");
    let mut built = Built::default();
    read.build_children(&mut built, &Segments::root("isa"));
    assert_eq!(built.paths, ["isa/inner", "isa/inner/parts/access"]);
}

#[declaration(referable)]
pub struct Prop {
    #[yaml(key = "of")]
    of: Option<Reference<Prop>>,
}

#[test]
fn a_type_that_refers_to_itself_is_walked() {
    let directory = TempDir::new().expect("a temporary directory");
    let root = directory.path();
    write(root, "prop.yaml", "of: !ref isa/other");
    let read = read_root::<Prop>(root, "prop.yaml").expect("the property");
    let mut built = Built::default();
    read.build_children(&mut built, &Segments::root("isa"));
    assert_eq!(built.paths, Vec::<String>::new());
}

/// A record whose list of samples is in a directory of its own.
#[declaration]
pub struct Counted {
    #[yaml(key = "count")]
    count: Integer,
    #[child(directory = "racks", list = "sample.yaml", item = "sample.yaml")]
    samples: Directory<Sample>,
}

/// A union told apart by a tag word.
#[declaration]
#[yaml(tag = "kind")]
pub enum Tagged {
    #[yaml(word = "counted")]
    Counted(Counted),
    #[yaml(word = "none")]
    Nothing,
}

/// A record of collections only, which an addition can add to.
#[declaration]
pub struct Named {
    #[yaml(key = "names", item = "sample.yaml")]
    names: Directory<Sample>,
    #[child(directory = "named", list = "sample.yaml", item = "sample.yaml")]
    listed: Directory<Sample>,
}

/// A union told apart by a key.
#[declaration]
pub enum Keyed {
    #[yaml(key = "names")]
    Named(Named),
}

/// A union told apart by a word.
#[declaration]
pub enum Worded {
    #[yaml(word = "none")]
    Nothing,
    Counted(Counted),
}

#[declaration]
pub struct Unions {
    #[yaml(key = "tagged")]
    tagged: Tagged,
    #[yaml(key = "keyed")]
    keyed: Keyed,
    #[yaml(key = "worded")]
    worded: Worded,
}

/// What a record holds when its items are additions: a part, a list in a directory and a union.
#[declaration]
pub struct Rack {
    #[child(directory = "parts", file = "counted.yaml", part = "counted")]
    counted: Counted,
    #[child(directory = "shelf", list = "sample.yaml", item = "sample.yaml")]
    samples: Directory<Sample>,
    #[yaml(key = "keyed")]
    keyed: Keyed,
}

/// A list of samples in `directory`, each with a file.
fn samples(root: &Path, directory: &str, names: &[&str]) {
    let list: String = names
        .iter()
        .fold(String::new(), |list, name| list + "- " + name + "\n");
    write(root, &format!("{directory}/sample.yaml"), &list);
    for name in names {
        write(root, &format!("{directory}/{name}/sample.yaml"), "count: 1");
    }
}

#[test]
fn each_union_walks_the_record_of_its_branch() {
    let directory = TempDir::new().expect("a temporary directory");
    let root = directory.path();
    write(
        root,
        "unions.yaml",
        "tagged: {kind: counted, count: 1}\nkeyed: {names: [K]}\nworded: {count: 3}",
    );
    samples(root, "racks", &["A"]);
    samples(root, ".", &["K"]);
    samples(root, "named", &["N"]);
    let read = read_root::<Unions>(root, "unions.yaml").expect("the unions");
    let mut built = Built::default();
    read.build_children(&mut built, &Segments::root("isa"));
    assert_eq!(
        built.paths,
        ["isa/racks/A", "isa/K", "isa/named/N", "isa/racks/A"]
    );
}

#[test]
fn an_addition_walks_what_it_adds_below_the_path_of_its_item() {
    let directory = TempDir::new().expect("a temporary directory");
    let root = directory.path();
    write(root, "rack.yaml", "keyed: {names: [K]}");
    write(root, "parts/counted.yaml", "{}");
    samples(root, "parts/racks", &["P"]);
    samples(root, "shelf", &["S"]);
    write(root, "K/sample.yaml", "count: 1");
    samples(root, "named", &["N"]);
    let addition = read_root::<RackAddition>(root, "rack.yaml").expect("the addition");
    let mut built = Built::default();
    addition.build_children(&mut built, &Segments::root("isa/R"));
    assert_eq!(
        built.paths,
        [
            "isa/R/parts/counted/racks/P",
            "isa/R/shelf/S",
            "isa/R/K",
            "isa/R/named/N"
        ]
    );
}
