//! Every declaration keeps the place it was read at (0091).

use std::fs;
use std::path::Path;

use bedrock_declaration::augment::element::Element;
use bedrock_declaration::collection::{Directory, Map};
use bedrock_declaration::failure::kind::Kind;
use bedrock_declaration::failure::place::Place;
use bedrock_declaration::reading::from_yaml::FromYaml;
use bedrock_declaration::reading::located::Located;
use bedrock_declaration::value::bit_pattern::BitPattern;
use bedrock_declaration::value::bit_pattern::bit::Bit;
use bedrock_declaration::value::integer::Integer;
use bedrock_declaration::value::text::format::part::Part;
use bedrock_declaration::value::text::{Format, Latex};
use bedrock_declaration::{Context, declaration};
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
pub struct Holder {
    #[yaml(key = "sample")]
    sample: Sample,
    #[yaml(key = "access")]
    access: Access,
}

#[declaration]
pub struct Keyed {
    #[yaml(key = "samples")]
    samples: Map<Sample>,
}

/// Three bit patterns, each written in a scalar form of its own.
#[declaration]
pub struct Patterns {
    #[yaml(key = "plain")]
    plain: BitPattern,
    #[yaml(key = "single")]
    single: BitPattern,
    #[yaml(key = "double")]
    double: BitPattern,
}

#[declaration]
pub struct Syntax {
    #[yaml(key = "syntax")]
    syntax: Format<Sample>,
    #[yaml(key = "quoted")]
    quoted: Format<Sample>,
}

/// A directory with no file of its own whose one child is a file it requires.
#[declaration(root)]
pub struct Titled {
    #[child(file = "title.yaml")]
    title: Latex,
}

/// A directory with no file of its own: it holds only children.
#[declaration(root)]
pub struct Shelf {
    #[child(list = "sample.yaml", item = "sample.yaml")]
    samples: Directory<Sample>,
}

fn write(root: &Path, file: &str, text: &str) {
    let path = root.join(file);
    fs::create_dir_all(path.parent().expect("a parent")).expect("the directory is made");
    fs::write(path, text).expect("the file is written");
}

fn read<T: FromYaml>(root: &Path, file: &str) -> T {
    Context::read_file(&root.join(file), None).expect("the file reads")
}

/// The text a place covers in its source.
fn covered(place: &Place) -> &str {
    let text: &str = place.source().inner();
    &text[place.span().offset()..place.span().offset() + place.span().len()]
}

/// The file a place is in.
fn file(place: &Place) -> &Path {
    Path::new(place.source().name())
}

#[test]
fn a_record_keeps_its_mapping() {
    let directory = TempDir::new().expect("a temporary directory");
    let root = directory.path();
    write(
        root,
        "holder.yaml",
        "sample:\n  count: 1\n  note: n\naccess: read\n",
    );
    let holder: Holder = read(root, "holder.yaml");
    let Sample::Literal(sample) = holder.sample() else {
        panic!("a literal");
    };
    let text = covered(sample.place());
    assert!(text.starts_with("count: 1"), "{text:?}");
    assert!(text.trim_end().ends_with("note: n"), "{text:?}");
    assert_eq!(
        Located::place(holder.sample()).span(),
        sample.place().span()
    );
    let whole = covered(holder.place());
    assert!(whole.starts_with("sample:") && whole.trim_end().ends_with("access: read"));
}

#[test]
fn a_word_keeps_its_scalar() {
    let directory = TempDir::new().expect("a temporary directory");
    let root = directory.path();
    write(root, "holder.yaml", "sample:\n  count: 1\naccess: write\n");
    let holder: Holder = read(root, "holder.yaml");
    let Access::Write(place) = holder.access() else {
        panic!("the word write");
    };
    assert_eq!(covered(place), "write");
    assert_eq!(covered(holder.access().place()), "write");
}

#[test]
fn a_name_in_a_list_file_keeps_its_line() {
    let directory = TempDir::new().expect("a temporary directory");
    let root = directory.path();
    write(root, "sample.yaml", "- A\n- B\n");
    write(root, "A/sample.yaml", "count: 1\n");
    write(root, "B/sample.yaml", "count: 2\n");
    let shelf: Shelf = Context::read_root(root).expect("the shelf reads");
    let list = root.join("sample.yaml");
    let names: Vec<(&Path, &str)> = shelf
        .samples()
        .items()
        .iter()
        .map(|(_, name, _)| (file(name.place()), covered(name.place())))
        .collect();
    assert_eq!(names, [(list.as_path(), "A"), (list.as_path(), "B")]);
    assert_eq!(file(shelf.samples().place()), list);
}

#[test]
fn an_item_file_keeps_its_root() {
    let directory = TempDir::new().expect("a temporary directory");
    let root = directory.path();
    write(root, "sample.yaml", "- A\n");
    write(root, "A/sample.yaml", "count: 1\nnote: n\n");
    let shelf: Shelf = Context::read_root(root).expect("the shelf reads");
    let (_, _, Element::Item(sample)) = &shelf.samples().items()[0] else {
        panic!("an item");
    };
    let place = sample.place();
    assert_eq!(file(place), root.join("A/sample.yaml"));
    assert_eq!(place.span().offset(), 0);
    assert!(covered(place).trim_end().ends_with("note: n"));
}

#[test]
fn a_map_key_keeps_its_scalar() {
    let directory = TempDir::new().expect("a temporary directory");
    let root = directory.path();
    write(
        root,
        "keyed.yaml",
        "samples:\n  FIRST:\n    count: 1\n  SECOND:\n    count: 2\n",
    );
    let keyed: Keyed = read(root, "keyed.yaml");
    let keys: Vec<(&str, &str)> = keyed
        .samples()
        .items()
        .iter()
        .map(|(name, _)| (name.text().as_str(), covered(name.place())))
        .collect();
    assert_eq!(keys, [("FIRST", "FIRST"), ("SECOND", "SECOND")]);
    assert_eq!(
        file(keyed.samples().items()[0].0.place()),
        root.join("keyed.yaml")
    );
}

#[test]
fn a_root_missing_a_child_file_fails_at_no_place() {
    let directory = TempDir::new().expect("a temporary directory");
    let failures =
        Context::read_root::<Titled>(directory.path()).expect_err("title.yaml is missing");
    let failures: Vec<(&Kind, bool)> = failures
        .failures()
        .iter()
        .map(|failure| (failure.kind(), failure.place().is_some()))
        .collect();
    assert!(
        matches!(failures.as_slice(), [(Kind::File(_), false)]),
        "{failures:?}"
    );
}

/// The byte offset in `text` of the `index`th character after the first `prefix`.
fn offset_after(text: &str, prefix: &str, index: usize) -> usize {
    let start = text.find(prefix).expect("the prefix is in the text") + prefix.len();
    start
        + text[start..]
            .char_indices()
            .nth(index)
            .expect("the character is in the text")
            .0
}

#[test]
fn each_bit_keeps_its_character() {
    let directory = TempDir::new().expect("a temporary directory");
    let root = directory.path();
    // `é` takes two bytes: a span counts bytes, a YAML mark characters.
    let text = "# é\nplain: 0a_1b\nsingle: '0a_1b'\ndouble: \"0a_1b\"\n";
    write(root, "patterns.yaml", text);
    let patterns: Patterns = read(root, "patterns.yaml");
    for (pattern, prefix) in [
        (patterns.plain(), "plain: "),
        (patterns.single(), "single: '"),
        (patterns.double(), "double: \""),
    ] {
        let Bit::One(one) = &pattern.bits()[3] else {
            panic!("the bit at 3 is a one");
        };
        assert_eq!(one.span().len(), 1, "{prefix}");
        assert_eq!(
            one.span().offset(),
            offset_after(text, prefix, 3),
            "{prefix}"
        );
        assert_eq!(covered(one), "1");
        let Bit::Letter(letter) = &pattern.bits()[4] else {
            panic!("the bit at 4 is a letter");
        };
        assert_eq!(
            letter.place().span().offset(),
            offset_after(text, prefix, 4)
        );
        assert_eq!(covered(letter.place()), "b");
        let places: Vec<&str> = pattern
            .bits()
            .iter()
            .map(|bit| covered(bit.place()))
            .collect();
        assert_eq!(places, ["0", "a", "_", "1", "b"]);
    }
}

/// The span of the scalar a place-less character falls back to: the whole scalar.
fn scalar_span(text: &str, written: &str) -> (usize, usize) {
    (
        text.find(written).expect("the scalar is in the text"),
        written.len(),
    )
}

#[test]
fn a_pattern_not_written_as_read_places_each_bit_at_its_scalar() {
    let directory = TempDir::new().expect("a temporary directory");
    let root = directory.path();
    // `\x5F` is read as `_`: the text read is not written character for character, so each bit
    // takes the scalar's place.
    let text = "plain: 01\nsingle: '01'\ndouble: \"01\\x5F_\"\n";
    write(root, "patterns.yaml", text);
    let patterns: Patterns = read(root, "patterns.yaml");
    let places: Vec<(usize, usize)> = patterns
        .double()
        .bits()
        .iter()
        .map(|bit| (bit.place().span().offset(), bit.place().span().len()))
        .collect();
    let whole = scalar_span(text, "\"01\\x5F_\"");
    assert_eq!(places, [whole; 4]);
    assert!(matches!(patterns.double().bits()[2], Bit::Blank(_)));
}

#[test]
fn an_escape_whose_text_is_also_written_places_each_bit_at_its_scalar() {
    let directory = TempDir::new().expect("a temporary directory");
    let root = directory.path();
    // `"\x3101"` reads `101`, which the source also writes as the `1` of `x31` and `01`.
    let text = "plain: 01\nsingle: '01'\ndouble: \"\\x3101\"\n";
    write(root, "patterns.yaml", text);
    let patterns: Patterns = read(root, "patterns.yaml");
    let places: Vec<(usize, usize)> = patterns
        .double()
        .bits()
        .iter()
        .map(|bit| (bit.place().span().offset(), bit.place().span().len()))
        .collect();
    assert_eq!(places, [scalar_span(text, "\"\\x3101\""); 3]);
}

#[test]
fn a_block_or_folded_pattern_reads() {
    let directory = TempDir::new().expect("a temporary directory");
    let root = directory.path();
    let text = "plain: |-\n  01\nsingle: >-\n  0_\ndouble: \"01\"\n";
    write(root, "patterns.yaml", text);
    let patterns: Patterns = read(root, "patterns.yaml");
    // A block's source is more than its text with one character at each end, so each bit takes
    // the scalar's place.
    let plain: Vec<&str> = patterns
        .plain()
        .bits()
        .iter()
        .map(|bit| covered(bit.place()))
        .collect();
    assert_eq!(plain, ["|-\n  01\n"; 2]);
    let folded: Vec<&str> = patterns
        .single()
        .bits()
        .iter()
        .map(|bit| covered(bit.place()))
        .collect();
    assert_eq!(folded, [">-\n  0_\n"; 2]);
}

#[test]
fn a_folded_line_break_places_each_character_at_its_scalar() {
    let directory = TempDir::new().expect("a temporary directory");
    let root = directory.path();
    let text = "syntax: >-\n  A {src}\n  B\nquoted: x\n";
    write(root, "syntax.yaml", text);
    let syntax: Syntax = read(root, "syntax.yaml");
    let Part::Placeholder(item) = &syntax.syntax().parts()[1] else {
        panic!("the second part is `src`");
    };
    let span = item.place().span();
    let written = &text[text.find(">-").expect("the scalar")..text.find("quoted").expect("next")];
    let (offset, _) = scalar_span(text, written);
    assert_eq!(span.offset(), offset);
    assert!(covered(item.place()).starts_with(">-"));
    assert!(covered(item.place()).trim_end().ends_with('B'));
}

#[test]
fn a_placeholder_after_a_multi_byte_character_is_placed_exactly() {
    let directory = TempDir::new().expect("a temporary directory");
    let root = directory.path();
    let text = "syntax: \"é{src} ü{dst}\"\nquoted: x\n";
    write(root, "syntax.yaml", text);
    let syntax: Syntax = read(root, "syntax.yaml");
    let places: Vec<(&str, usize)> = syntax
        .syntax()
        .parts()
        .iter()
        .filter_map(|part| match part {
            Part::Placeholder(item) => Some((covered(item.place()), item.place().span().offset())),
            Part::Text(_) => None,
        })
        .collect();
    assert_eq!(
        places,
        [
            ("src", text.find("{src}").expect("src") + 1),
            ("dst", text.find("{dst}").expect("dst") + 1),
        ]
    );
}

#[test]
fn a_placeholder_keeps_its_characters() {
    let directory = TempDir::new().expect("a temporary directory");
    let root = directory.path();
    let text = "# é\nsyntax: \"FSINHA.{size} {src}, {dst}\"\nquoted: 'it''s {src}'\n";
    write(root, "syntax.yaml", text);
    let syntax: Syntax = read(root, "syntax.yaml");
    let placeholders = |format: &Format<Sample>| -> Vec<(usize, usize)> {
        format
            .parts()
            .iter()
            .filter_map(|part| match part {
                Part::Placeholder(item) => {
                    let span = item.place().span();
                    Some((span.offset(), span.len()))
                }
                Part::Text(_) => None,
            })
            .collect()
    };
    let src = text.find("{src}").expect("src") + 1;
    assert_eq!(
        placeholders(syntax.syntax()),
        [
            (text.find("{size}").expect("size") + 1, 4),
            (src, 3),
            (text.find("{dst}").expect("dst") + 1, 3),
        ]
    );
    let Part::Placeholder(item) = &syntax.syntax().parts()[3] else {
        panic!("the fourth part is `src`");
    };
    assert_eq!(covered(item.place()), "src");
    // `''` is one `'`: the text read is not written character for character, so its
    // placeholder takes the scalar's place.
    assert_eq!(
        placeholders(syntax.quoted()),
        [scalar_span(text, "'it''s {src}'")]
    );
}
