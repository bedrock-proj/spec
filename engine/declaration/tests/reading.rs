//! Stage 2: what `#[declaration]` types and the shared types read, and how they fail.

use std::fs;
use std::path::Path;

use bedrock_declaration::augment::element::Element;
use bedrock_declaration::collection::{Directory, List, Map, OrderedList};
use bedrock_declaration::failure::kind::Kind;
use bedrock_declaration::failure::kind::shape::Shape;
use bedrock_declaration::layout::layout_field::LayoutField;
use bedrock_declaration::reading::from_yaml::FromYaml;
use bedrock_declaration::reference::Reference;
use bedrock_declaration::reference::path::Path as ReferencePath;
use bedrock_declaration::set::Set;
use bedrock_declaration::set::range::Range;
use bedrock_declaration::value::bit_pattern::BitPattern;
use bedrock_declaration::value::boolean::Boolean;
use bedrock_declaration::value::field_value::FieldValue;
use bedrock_declaration::value::integer::Integer;
use bedrock_declaration::value::letter::Letter;
use bedrock_declaration::value::name::Name;
use bedrock_declaration::value::text::{Format, Latex};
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
pub struct Presence {
    #[yaml(key = "initial")]
    initial: Integer,
}

#[declaration]
#[yaml(tag = "kind")]
pub enum FieldKind {
    #[yaml(word = "presence")]
    Presence(Presence),
    #[yaml(word = "selector")]
    Selector,
}

#[declaration]
pub struct SizeFixed {
    #[yaml(key = "operand")]
    operand: Integer,
    #[yaml(key = "size")]
    size: Integer,
}

#[declaration]
pub struct ValueFixed {
    #[yaml(key = "operand")]
    operand: Integer,
    #[yaml(key = "value")]
    value: Integer,
}

#[declaration]
pub struct OtherFixed {
    #[yaml(key = "operand")]
    operand: Integer,
}

#[declaration]
pub enum Fixed {
    #[yaml(key = "size")]
    Size(SizeFixed),
    #[yaml(key = "value")]
    Value(ValueFixed),
    Other(OtherFixed),
}

#[declaration]
pub enum Marked {
    #[yaml(key = "size")]
    Size(SizeFixed),
}

#[declaration]
pub enum Width {
    #[yaml(word = "implementation")]
    Implementation,
    #[yaml(reference)]
    Sample(Reference<Sample>),
    Value(Integer),
}

#[declaration]
pub enum Step {
    #[yaml(word = "access")]
    Access,
    Either(Reference<dyn Either>),
}

#[declaration]
#[yaml(tag = "kind")]
pub enum WideKind {
    Base(FieldKind),
    #[yaml(word = "number")]
    Number,
}

/// What a place takes when it takes a sample or a presence.
pub trait Either {}

impl Either for Sample {}

impl Either for Presence {}

#[declaration]
#[yaml(shorthand)]
pub struct Reset {
    #[yaml(key = "cold")]
    cold: Width,
    #[yaml(key = "warm")]
    warm: Width,
}

#[declaration]
pub struct Excluding {
    #[yaml(key = "profile")]
    profile: Sample,
    #[yaml(key = "excluded", base = profile)]
    excluded: Option<Set<Sample>>,
}

#[declaration]
pub struct Typed {
    #[yaml(key = "returns", base = "c/abi/types")]
    returns: Sample,
}

#[declaration]
pub struct Listed {
    #[yaml(key = "items")]
    items: List<Sample>,
}

#[declaration]
pub enum Slot {
    #[yaml(key = "items")]
    Listed(Listed),
    Other(OtherFixed),
}

/// An item of an ordered list that names itself.
#[declaration]
pub struct NamedCount {
    #[yaml(key = "name")]
    name: Name,
    #[yaml(key = "count")]
    count: Integer,
}

#[declaration]
pub struct Event {
    #[yaml(key = "code")]
    #[child(file = "code.yaml", part = "code")]
    code: Option<Integer>,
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
pub struct Shelf {
    #[yaml(key = "samples", item = "sample.yaml")]
    samples: Directory<Sample>,
}

#[declaration]
pub struct GenericShelf<T> {
    #[yaml(key = "samples", item = "sample.yaml")]
    samples: Directory<T>,
}

fn read<T: FromYaml>(yaml: &str) -> Result<T, Failures> {
    let directory = TempDir::new().expect("a temporary directory");
    let file = directory.path().join("value.yaml");
    fs::write(&file, yaml).expect("the file is written");
    Context::read_file(&file, None)
}

fn failure_kinds<T: FromYaml + std::fmt::Debug>(yaml: &str) -> Vec<Kind> {
    let failures = read::<T>(yaml).expect_err("the YAML fails");
    failures
        .failures()
        .iter()
        .map(|failure| failure.kind().clone())
        .collect()
}

fn integer(yaml: &str) -> u64 {
    *read::<Integer>(yaml).expect("an integer").value()
}

#[test]
fn an_integer_is_decimal_hexadecimal_or_binary_up_to_64_bits() {
    assert_eq!(integer("42"), 42);
    assert_eq!(integer("0x7FC00000"), 0x7FC0_0000);
    assert_eq!(integer("0b101"), 5);
    assert_eq!(integer("18444492273895866368"), 18_444_492_273_895_866_368);
}

#[test]
fn a_field_value_is_a_number_and_a_quoted_bit_string_fails() {
    let value = read::<FieldValue>("0b0101").expect("a field value");
    assert_eq!(*value.value(), 5);
    assert_eq!(
        failure_kinds::<FieldValue>("\"0101\""),
        [Kind::Integer("0101".to_owned())]
    );
}

#[test]
fn a_quoted_or_negative_integer_fails() {
    assert_eq!(
        failure_kinds::<Integer>("'5'"),
        [Kind::Integer("5".to_owned())]
    );
    assert_eq!(
        failure_kinds::<Integer>("-1"),
        [Kind::Integer("-1".to_owned())]
    );
}

#[test]
fn a_referable_type_takes_a_reference() {
    let Sample::Reference(reference) = read::<Sample>("!ref isa/size#Q").expect("a reference")
    else {
        panic!("a reference");
    };
    assert_eq!(
        reference.path(),
        &ReferencePath::Absolute("isa/size#Q".to_owned())
    );
}

#[test]
fn a_type_that_is_not_referable_fails_on_a_reference() {
    assert_eq!(
        failure_kinds::<Integer>("!ref isa/size#Q"),
        [Kind::Tag("!ref".to_owned())]
    );
    assert_eq!(
        failure_kinds::<Latex>("!ref ./IMM"),
        [Kind::Tag("!ref".to_owned())]
    );
    assert_eq!(
        failure_kinds::<Presence>("PRESENCE"),
        [Kind::Shape(Shape::Mapping)]
    );
}

#[test]
fn a_reference_has_a_path_and_the_tag_ref() {
    assert_eq!(
        failure_kinds::<Sample>("!ref size#Q"),
        [Kind::Path("size#Q".to_owned())]
    );
    assert_eq!(
        failure_kinds::<Sample>("!other isa/size"),
        [Kind::Tag("!other".to_owned())]
    );
    assert_eq!(
        failure_kinds::<Sample>("!ref [1]"),
        [Kind::TaggedCollection]
    );
}

#[test]
fn booleans_letters_and_bit_patterns_read_their_characters() {
    assert!(*read::<Boolean>("true").expect("a boolean").value());
    assert_eq!(
        failure_kinds::<Boolean>("yes"),
        [Kind::Boolean("yes".to_owned())]
    );
    assert!(read::<Letter>("T").is_ok());
    assert_eq!(
        failure_kinds::<Letter>("TT"),
        [Kind::Letter("TT".to_owned())]
    );
    let bits = read::<BitPattern>("\"01_aZ\"").expect("a bit pattern");
    assert_eq!(bits.bits().len(), 5);
    assert_eq!(failure_kinds::<BitPattern>("\"012\""), [Kind::Bit('2')]);
}

#[test]
fn a_record_reads_its_keys_and_optional_keys_may_be_missing() {
    let Sample::Literal(sample) = read::<Sample>("count: 3").expect("a sample") else {
        panic!("a literal");
    };
    assert!(sample.note().is_none());
    assert_eq!(*sample.count().value(), 3);
}

#[test]
fn a_record_fails_at_every_place_at_once() {
    assert_eq!(
        failure_kinds::<Sample>("count: x\nnote: n\nextra: 1"),
        [
            Kind::Integer("x".to_owned()),
            Kind::UnknownKey("extra".to_owned())
        ]
    );
    assert_eq!(
        failure_kinds::<Sample>("note: n"),
        [Kind::MissingKey("count")]
    );
}

#[test]
fn a_scalar_in_a_record_place_is_a_name() {
    let Sample::Reference(reference) = read::<Sample>("SAMPLE").expect("a name") else {
        panic!("a reference");
    };
    assert_eq!(
        reference.path(),
        &ReferencePath::Name {
            base: None,
            name: "SAMPLE".to_owned()
        }
    );
}

#[test]
fn a_word_enum_takes_only_its_words() {
    assert!(matches!(
        read::<Access>("write").expect("a word"),
        Access::Write(_)
    ));
    assert_eq!(
        failure_kinds::<Access>("execute"),
        [Kind::Word("execute".to_owned())]
    );
}

#[test]
fn a_layout_field_kind_chooses_a_branch_with_its_keys() {
    let field =
        read::<LayoutField<FieldKind>>("letter: P\ndescription: d\nkind: presence\ninitial: 0")
            .expect("a field");
    let LayoutField::Literal(field) = field else {
        panic!("a literal");
    };
    assert!(matches!(field.kind(), Some(FieldKind::Presence(_))));
    assert_eq!(
        failure_kinds::<LayoutField<FieldKind>>("letter: P\ndescription: d\nkind: presence"),
        [Kind::MissingKey("initial")]
    );
    assert_eq!(
        failure_kinds::<LayoutField<FieldKind>>(
            "letter: P\ndescription: d\nkind: selector\ninitial: 0"
        ),
        [Kind::UnknownKey("initial".to_owned())]
    );
}

#[test]
fn a_layout_without_kinds_fails_on_a_kind() {
    assert_eq!(
        failure_kinds::<LayoutField>("letter: P\ndescription: d\nkind: presence"),
        [Kind::UnknownKey("kind".to_owned())]
    );
}

#[test]
fn a_set_is_an_item_a_range_or_a_list_of_sets() {
    let set = read::<Set<Integer>>("[1, {start: 2, end: 0xFFFF}, [3]]").expect("a set");
    let Set::List(sets, _) = set else {
        panic!("a list")
    };
    assert!(matches!(
        sets.as_slice(),
        [Set::Item(_), Set::Range(_), Set::List(..)]
    ));
    assert!(matches!(
        read::<Set<Integer>>("1").expect("a set"),
        Set::Item(_)
    ));
}

#[test]
fn names_under_collection_are_looked_up_in_it() {
    let set =
        read::<Set<Sample>>("collection: !ref isa/registers/GENERAL\nrange: {start: R0, end: R15}")
            .expect("a set");
    let Set::Range(range) = set else {
        panic!("a range");
    };
    let Sample::Reference(start) = range.start() else {
        panic!("a name");
    };
    assert_eq!(
        start.path(),
        &ReferencePath::Name {
            base: Some(Box::new(ReferencePath::Absolute(
                "isa/registers/GENERAL".to_owned()
            ))),
            name: "R0".to_owned()
        }
    );
    assert_eq!(
        failure_kinds::<Set<Sample>>(
            "collection: !ref isa/registers/GENERAL\nrange: {start: R0, end: R1}\nlist: [R0]"
        ),
        [Kind::SetCollection]
    );
}

#[test]
fn a_list_collection_names_its_items_once() {
    assert!(read::<List<Sample>>("- {name: A, count: 1}\n- {name: B, count: 2}").is_ok());
    assert_eq!(
        failure_kinds::<List<Sample>>("- {name: A, count: 1}\n- {name: A, count: 2}"),
        [Kind::Repeated("A".to_owned())]
    );
    assert_eq!(
        failure_kinds::<List<Sample>>("- {count: 1}"),
        [Kind::MissingKey("name")]
    );
}

#[test]
fn an_item_missing_a_required_key_is_an_addition_of_collections_only() {
    let list = read::<List<Sample>>("- {name: A, count: 1}\n- {name: B}").expect("the list");
    let kinds: Vec<bool> = list
        .items()
        .values()
        .map(|element| matches!(element, Element::Addition(_)))
        .collect();
    assert_eq!(kinds, [false, true]);
    // B writes no `count`, so it is an addition, which cannot set the note.
    assert_eq!(
        failure_kinds::<List<Sample>>("- {name: A, count: 1}\n- {name: B, note: n}"),
        [Kind::AdditionValue]
    );
}

#[test]
fn format_text_reads_its_placeholders() {
    assert!(read::<Format<Range<Integer>>>("R{n}").is_ok());
    assert_eq!(
        failure_kinds::<Format<Range<Integer>>>("R{n"),
        [Kind::Placeholder]
    );
}

#[test]
fn a_marking_key_chooses_a_branch_and_none_takes_the_default() {
    assert!(matches!(
        read::<Fixed>("operand: 1\nsize: 2").expect("a size"),
        Fixed::Size(_)
    ));
    assert!(matches!(
        read::<Fixed>("operand: 1").expect("the default"),
        Fixed::Other(_)
    ));
    assert_eq!(
        failure_kinds::<Fixed>("operand: 1\nsize: 2\nvalue: 3"),
        [Kind::Branches(vec!["size".to_owned(), "value".to_owned()])]
    );
    assert_eq!(failure_kinds::<Marked>("operand: 1"), [Kind::NoBranch]);
}

#[test]
fn a_scalar_that_is_no_word_takes_the_other_branch() {
    assert!(matches!(
        read::<Width>("implementation").expect("a word"),
        Width::Implementation(_)
    ));
    assert!(matches!(
        read::<Width>("64").expect("a value"),
        Width::Value(_)
    ));
    assert_eq!(
        failure_kinds::<Width>("wide"),
        [Kind::Integer("wide".to_owned())]
    );
}

#[test]
fn a_reference_chooses_the_branch_that_holds_a_reference() {
    assert!(matches!(
        read::<Width>("!ref isa/size#Q").expect("a reference"),
        Width::Sample(_)
    ));
    assert!(matches!(
        read::<Step>("!ref isa/instructions/AFENCE").expect("a reference"),
        Step::Either(_)
    ));
    assert!(matches!(
        read::<Step>("access").expect("a word"),
        Step::Access(_)
    ));
}

#[test]
fn a_tag_word_that_is_not_its_own_goes_to_the_base() {
    let field =
        read::<LayoutField<WideKind>>("letter: P\ndescription: d\nkind: presence\ninitial: 0")
            .expect("a base kind");
    let LayoutField::Literal(field) = field else {
        panic!("a literal");
    };
    assert!(matches!(field.kind(), Some(WideKind::Base(_))));
    assert!(read::<LayoutField<WideKind>>("letter: P\ndescription: d\nkind: number").is_ok());
    assert_eq!(
        failure_kinds::<LayoutField<WideKind>>("letter: P\ndescription: d\nkind: other"),
        [Kind::Word("other".to_owned())]
    );
}

#[test]
fn a_place_taking_a_trait_takes_only_references() {
    assert_eq!(
        read::<Reference<dyn Either>>("!ref isa/size#Q")
            .expect("a reference")
            .path(),
        &ReferencePath::Absolute("isa/size#Q".to_owned())
    );
    assert!(read::<Reference<dyn Either>>("size").is_ok());
    assert_eq!(
        failure_kinds::<Reference<dyn Either>>("count: 1"),
        [Kind::ReferenceOnly]
    );
}

#[test]
fn a_shorthand_scalar_sets_every_field() {
    let reset = read::<Reset>("implementation").expect("a shorthand");
    assert!(matches!(reset.warm(), Width::Implementation(_)));
    let reset = read::<Reset>("!ref isa/control_registers/BOOTPC").expect("a shorthand");
    assert!(matches!(reset.cold(), Width::Sample(_)));
    assert!(read::<Reset>("cold: 0\nwarm: implementation").is_ok());
}

#[test]
fn names_under_a_base_field_are_looked_up_in_its_target() {
    let excluding =
        read::<Excluding>("profile: !ref isa/ea/profiles/P\nexcluded: [A]").expect("a record");
    let Some(Set::List(sets, _)) = excluding.excluded() else {
        panic!("a list");
    };
    let [Set::Item(Sample::Reference(name))] = sets.as_slice() else {
        panic!("one name");
    };
    assert_eq!(
        name.path(),
        &ReferencePath::Name {
            base: Some(Box::new(ReferencePath::Absolute(
                "isa/ea/profiles/P".to_owned()
            ))),
            name: "A".to_owned()
        }
    );
}

#[test]
fn a_relative_path_keeps_its_base() {
    let excluding = read::<Excluding>("profile: !ref isa/ea/profiles/P\nexcluded: [!ref ./IMM]")
        .expect("a record");
    let Some(Set::List(sets, _)) = excluding.excluded() else {
        panic!("a list");
    };
    let [Set::Item(Sample::Reference(item))] = sets.as_slice() else {
        panic!("one reference");
    };
    assert_eq!(
        item.path(),
        &ReferencePath::Relative {
            base: Box::new(ReferencePath::Absolute("isa/ea/profiles/P".to_owned())),
            path: "IMM".to_owned()
        }
    );
}

#[test]
fn a_relative_path_without_a_base_fails() {
    assert_eq!(
        failure_kinds::<Sample>("!ref ./IMM"),
        [Kind::RelativeWithoutBase]
    );
}

#[test]
fn names_under_a_base_path_are_looked_up_in_it() {
    let typed = read::<Typed>("returns: int").expect("a record");
    let Sample::Reference(name) = typed.returns() else {
        panic!("a name");
    };
    assert_eq!(
        name.path(),
        &ReferencePath::Name {
            base: Some(Box::new(ReferencePath::Absolute("c/abi/types".to_owned()))),
            name: "int".to_owned()
        }
    );
}

#[test]
fn a_union_is_an_item_when_the_branch_its_key_chooses_writes_its_required_keys() {
    let slots = read::<OrderedList<Slot>>("- items: [{name: B, count: 1}]\n- operand: 1")
        .expect("the slots");
    assert!(
        slots
            .items()
            .iter()
            .all(|element| matches!(element, Element::Item(_)))
    );
}

#[test]
fn an_ordered_list_addition_names_the_item_it_adds_to() {
    let named =
        read::<OrderedList<NamedCount>>("- {name: A, count: 1}\n- {name: B}").expect("the list");
    let kinds: Vec<bool> = named
        .items()
        .iter()
        .map(|element| matches!(element, Element::Addition(_)))
        .collect();
    assert_eq!(kinds, [false, true]);
    // An addition keeps the name it joins by, and must write it.
    assert_eq!(
        failure_kinds::<OrderedList<NamedCount>>("- {}"),
        [Kind::MissingKey("name")]
    );
    // The branch with no key has no name to join by.
    assert_eq!(
        failure_kinds::<OrderedList<Slot>>("- {}"),
        [Kind::UnnamedAddition]
    );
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
fn a_value_comes_from_its_key_or_its_own_file_but_not_both() {
    let directory = TempDir::new().expect("a temporary directory");
    let root = directory.path();
    write(root, "event.yaml", "code: 1");
    assert!(read_root::<Event>(root, "event.yaml").is_ok());
    write(root, "code.yaml", "2");
    let kinds: Vec<Kind> = read_root::<Event>(root, "event.yaml")
        .expect_err("both")
        .failures()
        .iter()
        .map(|failure| failure.kind().clone())
        .collect();
    assert_eq!(kinds, [Kind::KeyAndFile("code")]);
    write(root, "event.yaml", "{}");
    let event = read_root::<Event>(root, "event.yaml").expect("the file");
    assert_eq!(event.code().as_ref().map(|code| *code.value()), Some(2));
}

#[test]
fn children_are_read_from_their_files() {
    let directory = TempDir::new().expect("a temporary directory");
    let root = directory.path();
    write(root, "root.yaml", "title: t");
    write(root, "sample.yaml", "- A\n- B");
    write(root, "A/sample.yaml", "count: 1");
    write(root, "B/sample.yaml", "{}");
    write(root, "parts/access.yaml", "read");
    let read = read_root::<Root>(root, "root.yaml").expect("the root");
    assert!(read.absent().is_none());
    assert!(matches!(read.access(), Access::Read(_)));
}

#[test]
fn names_under_a_key_are_read_beside_the_file() {
    let directory = TempDir::new().expect("a temporary directory");
    let root = directory.path();
    write(root, "shelf.yaml", "samples: [A, B]");
    write(root, "A/sample.yaml", "count: 1");
    write(root, "B/sample.yaml", "{}");
    assert!(read_root::<Shelf>(root, "shelf.yaml").is_ok());
    write(root, "shelf.yaml", "samples: [A, C]");
    let failures = read_root::<Shelf>(root, "shelf.yaml").expect_err("C is missing");
    let kinds: Vec<&Kind> = failures
        .failures()
        .iter()
        .map(bedrock_declaration::Failure::kind)
        .collect();
    assert!(matches!(kinds[..], [Kind::File(_)]));
}

#[test]
fn a_child_file_that_is_missing_fails_where_it_is_asked_for() {
    let directory = TempDir::new().expect("a temporary directory");
    let root = directory.path();
    write(root, "root.yaml", "title: t");
    write(root, "sample.yaml", "- A");
    let failures = read_root::<Root>(root, "root.yaml").expect_err("files are missing");
    let missing = failures
        .failures()
        .iter()
        .filter(|failure| matches!(failure.kind(), Kind::File(_)))
        .count();
    assert_eq!(missing, 2);
    assert!(
        failures
            .failures()
            .iter()
            .all(|failure| failure.place().is_some())
    );
}

#[declaration]
pub struct OtherRoot {
    #[yaml(key = "title")]
    title: Latex,
    #[child(list = "sample.yaml", item = "other.yaml")]
    samples: Directory<Sample>,
}

#[test]
fn the_item_file_is_the_places() {
    let directory = TempDir::new().expect("a temporary directory");
    let root = directory.path();
    write(root, "root.yaml", "title: t");
    write(root, "sample.yaml", "- A");
    write(root, "A/sample.yaml", "count: 1");
    let failures = read_root::<OtherRoot>(root, "root.yaml").expect_err("other.yaml is missing");
    let kinds: Vec<&Kind> = failures
        .failures()
        .iter()
        .map(bedrock_declaration::Failure::kind)
        .collect();
    assert!(matches!(kinds[..], [Kind::File(_)]));
    write(root, "A/other.yaml", "count: 1");
    assert!(read_root::<OtherRoot>(root, "root.yaml").is_ok());
}

#[test]
fn a_generic_record_reads_names_under_a_key() {
    let directory = TempDir::new().expect("a temporary directory");
    let root = directory.path();
    write(root, "shelf.yaml", "samples: [A]");
    write(root, "A/sample.yaml", "count: 1");
    assert!(read_root::<GenericShelf<Sample>>(root, "shelf.yaml").is_ok());
}

/// saphyr rejects a key written twice in one mapping as it loads the file, at the second key, so
/// a collection `Map` adds no check of its own.
#[test]
fn a_repeated_map_key_fails() {
    let text = "FIRST:\n  count: 1\nSECOND:\n  count: 2\nFIRST:\n  count: 3\n";
    let failures = read::<Map<Sample>>(text).expect_err("FIRST is written twice");
    let found: Vec<(&Kind, usize)> = failures
        .failures()
        .iter()
        .map(|failure| {
            (
                failure.kind(),
                failure.place().as_ref().expect("a place").span().offset(),
            )
        })
        .collect();
    assert!(
        matches!(found[..], [(Kind::Yaml(_), offset)] if offset == text.rfind("FIRST").expect("the second key")),
        "{found:?}"
    );
}

#[declaration]
pub struct OptionalShelf {
    #[yaml(key = "title")]
    title: Latex,
    #[yaml(key = "samples", item = "sample.yaml")]
    samples: Option<Directory<Sample>>,
}

#[test]
fn names_under_a_key_that_is_missing_are_none_or_fail() {
    let directory = TempDir::new().expect("a temporary directory");
    let root = directory.path();
    write(root, "shelf.yaml", "title: t");
    let shelf = read_root::<OptionalShelf>(root, "shelf.yaml").expect("an optional key");
    assert!(shelf.samples().is_none());
    write(root, "shelf.yaml", "{}");
    let failures = read_root::<Shelf>(root, "shelf.yaml").expect_err("a required key");
    let found: Vec<(&Kind, usize)> = failures
        .failures()
        .iter()
        .map(|failure| {
            (
                failure.kind(),
                failure.place().as_ref().expect("a place").span().offset(),
            )
        })
        .collect();
    assert_eq!(found, [(&Kind::MissingKey("samples"), 0)]);
}
