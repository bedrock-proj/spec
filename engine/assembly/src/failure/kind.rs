use thiserror::Error;

#[derive(Debug, Clone, Error, PartialEq, Eq)]
pub enum Kind {
    // Assembly
    #[error("no listed extension is named `{0}`")]
    Unpaired(String),
    #[error("this listed extension has no addition")]
    NoAddition,
    #[error("this declaration refers to itself")]
    Cycle,
    #[error("`{0}` is declared twice")]
    Repeated(String),
    #[error("this pattern is a constant")]
    PatternConstant,
    // References
    #[error("no node is at this path")]
    NoTarget,
    #[error("the node at this path is of another kind")]
    WrongKind,
    #[error("this module does not see the node at this path")]
    OutOfScope,
    #[error("this name resolves to nothing")]
    Unresolved,
    // Names
    #[error("this alias's operand is no table field, so its value names no entry")]
    AliasNotTable,
    // Checks
    #[error("this range's start comes after its end")]
    RangeOrder,
    #[error("{value} does not fit in its field's {bits} bits")]
    Width { value: u64, bits: u32 },
    #[error("this event code field is not as wide as its format's {bits} bits")]
    EventCodeWidth { bits: u32 },
}
