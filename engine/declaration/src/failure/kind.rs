pub mod shape;

use thiserror::Error;

use crate::failure::kind::shape::Shape;

#[derive(Debug, Clone, Error, PartialEq, Eq)]
pub enum Kind {
    #[error("cannot read the file: {0}")]
    File(String),
    #[error("invalid YAML: {0}")]
    Yaml(String),
    #[error("the file holds no YAML document")]
    Empty,
    #[error("expected {0}")]
    Shape(Shape),
    #[error("unknown key `{0}`")]
    UnknownKey(String),
    #[error("missing key `{0}`")]
    MissingKey(&'static str),
    #[error("a required part of this record is missing")]
    MissingPart,
    #[error("an addition adds to collections only; it cannot set a value")]
    AdditionValue,
    #[error("an addition in a list with no keys names the item it adds to; this one has no name")]
    UnnamedAddition,
    #[error("the tag `{0}` is not `!ref`")]
    Tag(String),
    #[error("`!ref` tags only a scalar")]
    TaggedCollection,
    #[error("YAML aliases are not used")]
    Alias,
    #[error("`{0}` is not an integer")]
    Integer(String),
    #[error("`{0}` is not `true` or `false`")]
    Boolean(String),
    #[error("`{0}` is not one letter")]
    Letter(String),
    #[error("`{0}` is not `0`, `1`, `_` or a letter")]
    Bit(char),
    #[error("unknown word `{0}`")]
    Word(String),
    #[error("`{0}` is not a reference path")]
    Path(String),
    #[error("`./` needs a base its place names")]
    RelativeWithoutBase,
    #[error("the name `{0}` repeats")]
    Repeated(String),
    #[error("a placeholder is not closed")]
    Placeholder,
    #[error("a set under `collection` takes one of `range` and `list`")]
    SetCollection,
    #[error("the keys {} each choose a branch; a record takes one", .0.join(", "))]
    Branches(Vec<String>),
    #[error("no key chooses a branch")]
    NoBranch,
    #[error("this place takes only a reference")]
    ReferenceOnly,
    #[error("`{0}` is written both as a key and as its own file")]
    KeyAndFile(&'static str),
}
